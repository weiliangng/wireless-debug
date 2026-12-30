/* Exercise production pipeline/storage code with a posted-read MEM-AP model. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "../firmware/blackmagic/backend/wd_byte_ring.h"

typedef uint64_t target_addr64_t;
typedef struct adiv5_debug_port_s adiv5_debug_port_s;
struct adiv5_debug_port_s {
    uint32_t (*dp_read)(adiv5_debug_port_s *, uint16_t);
    unsigned version, quirks, fault;
    uint32_t (*low_access)(adiv5_debug_port_s *, uint8_t, uint16_t, uint32_t);
};
typedef struct { adiv5_debug_port_s *dp; } adiv5_access_port_s;
#define ADIV5_DP_QUIRK_MINDP 1U
#define ALIGN_32BIT 2U
#define ADIV5_LOW_READ 1U
#define ADIV5_AP_DRW 0x10cU
#define ADIV5_AP_TAR_LOW 0x104U
#define ADIV5_DP_RDBUFF 0xcU
static uint32_t address, posted;
static unsigned calls, inject_fault, primes, flushes;
static uint32_t adiv5_swd_read(adiv5_debug_port_s *dp, uint16_t reg)
{ (void)dp; (void)reg; return 0; }
static uint32_t other_transport(adiv5_debug_port_s *dp, uint16_t reg)
{ (void)dp; (void)reg; return 1; }
static uint32_t expected_word(uint32_t at) { return at ^ 0xa5a57831U; }
static void adi_ap_mem_access_setup(adiv5_access_port_s *ap, uint64_t src, unsigned align)
{ (void)ap; assert(align == ALIGN_32BIT); address = (uint32_t)src; }
static void adiv5_dp_write(adiv5_debug_port_s *dp, uint16_t reg, uint32_t value)
{ (void)dp; assert(reg == ADIV5_AP_TAR_LOW); address = value; }
static uint32_t adiv5_dp_low_access(adiv5_debug_port_s *dp, unsigned read, uint16_t reg, uint32_t value)
{
    (void)value; assert(read == ADIV5_LOW_READ);
    if (++calls == inject_fault) { dp->fault = 1; return 0; }
    if (reg == ADIV5_AP_DRW) {
        uint32_t result = posted;
        posted = expected_word(address);
        address = (address & ~1023U) | ((address + 4U) & 1023U);
        ++primes;
        return result;
    }
    assert(reg == ADIV5_DP_RDBUFF); ++flushes;
    return posted;
}
static uint32_t adiv5_swd_raw_access(adiv5_debug_port_s *dp, uint8_t read, uint16_t reg, uint32_t value)
{ return adiv5_dp_low_access(dp,read,reg,value); }
uint32_t wd_swd_stream_access(adiv5_debug_port_s *dp, uint8_t read, uint16_t reg, uint32_t value)
{ return adiv5_dp_low_access(dp,read,reg,value); }
#include "../firmware/blackmagic/perf/wd_swd_block.inc"

static void pipeline_tests(void)
{
    adiv5_debug_port_s dp = {adiv5_swd_read, 1, 0, 0, adiv5_swd_raw_access};
    adiv5_access_port_s ap = {&dp};
    uint8_t output[8193];
    const unsigned sizes[] = {8, 24, 512, 1024, 4096, 8192};
    const unsigned starts[] = {0, 4, 1000, 1016, 1020};
    for (unsigned s = 0; s < sizeof(sizes)/sizeof(sizes[0]); ++s)
        for (unsigned b = 0; b < sizeof(starts)/sizeof(starts[0]); ++b) {
            uint32_t src = 0x20000000U + starts[b];
            calls = inject_fault = primes = flushes = 0;
            memset(output, 0xcc, sizeof(output));
            /* Unaligned host destination must also work. */
            assert(wd_swd_read_block(&ap, output+1, src, sizes[s]));
            for (unsigned i = 0; i < sizes[s]; i += 4) {
                uint32_t word; memcpy(&word, output+1+i, 4);
                assert(word == expected_word(src+i));
            }
            assert(primes == sizes[s]/4);
            assert(flushes == (starts[b]+sizes[s]-1)/1024-starts[b]/1024+1);
            assert(calls == primes+flushes);
            assert(output[0] == 0xcc);
        }
    /* Every low-level failure stops without silently falling back/replaying. */
    for (unsigned fault = 1; fault <= 9; ++fault) {
        calls = 0; inject_fault = fault; dp.fault = 0;
        assert(wd_swd_read_block(&ap, output, 0x200003f8U, 24));
        if (fault <= 8) { assert(dp.fault); assert(calls == fault); }
        else assert(!dp.fault);
    }
    inject_fault = calls = 0; dp.fault = 0;
    assert(!wd_swd_read_block(&ap, output, 0x20000001U, 8));
    assert(!wd_swd_read_block(&ap, output, 0x20000000U, 4));
    assert(!wd_swd_read_block(&ap, output, 0x20000000U, 10));
    assert(!wd_swd_read_block(&ap, output, UINT32_MAX-3U, 8));
    dp.quirks = ADIV5_DP_QUIRK_MINDP;
    assert(!wd_swd_read_block(&ap, output, 0x20000000U, 8)); dp.quirks = 0;
    dp.version = 3;
    assert(!wd_swd_read_block(&ap, output, 0x20000000U, 8)); dp.version = 1;
    dp.dp_read = other_transport;
    assert(!wd_swd_read_block(&ap, output, 0x20000000U, 8));
    assert(!calls);
}

static uint32_t random_state = 12345;
static uint32_t next_random(void)
{ random_state = random_state*1664525U+1013904223U; return random_state; }
static uint8_t byte_at(uint32_t offset) { return (uint8_t)(offset*31U+7U); }
static void ring_tests(void)
{
    static wd_byte_ring ring;
    uint8_t input[8192];
    uint32_t produced = 0, consumed = 0;
    ring.head = ring.tail = UINT32_MAX-30000U;
    for (unsigned step = 0; step < 100000; ++step) {
        unsigned count = (next_random() >> 8) % sizeof(input)+1;
        if (next_random() & 0x10000U) {
            for (unsigned i = 0; i < count; ++i) input[i] = byte_at(produced+i);
            uint32_t before = wd_ring_used(&ring);
            bool fits = count <= wd_ring_free(&ring);
            assert(wd_ring_write(&ring, input, count) == fits);
            if (fits) produced += count;
            else assert(wd_ring_used(&ring) == before);
        } else {
            const uint8_t *data, *again;
            uint32_t available = wd_ring_peek(&ring, &data);
            /* EAGAIN means consume nothing and retry exactly the same data. */
            assert(available == wd_ring_peek(&ring, &again) && data == again);
            if (count > available) count = available;
            for (unsigned i = 0; i < count; ++i) assert(data[i] == byte_at(consumed+i));
            assert(wd_ring_consume(&ring, count)); consumed += count;
        }
        assert(wd_ring_used(&ring) == produced-consumed);
        assert(wd_ring_used(&ring)+wd_ring_free(&ring) == WD_RING_CAPACITY);
        assert(!wd_ring_consume(&ring, wd_ring_used(&ring)+1));
    }
}
#include "native_cli.c"
int main(void)
{
    pipeline_tests(); ring_tests(); cli_tests();
    puts("PASS posted SWD reads, TAR boundaries, faults, fallback, ring wrap, full and partial retry");
    return 0;
}
