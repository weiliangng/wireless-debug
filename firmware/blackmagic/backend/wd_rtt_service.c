/* Autonomous SCV2 RTT, serialized with the external debugger in its own task.
 * This is a memory-only client; no CPU control or debug-register writes.
 * SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef WD_RTT_SERVICE_NATIVE_TEST
#include "general.h"
#include "platform.h"
#include "target_internal.h"
#include "gdb_main.h"
#include "gdb_packet.h"
#include "cortex.h"
#include "cortexm.h"
#include "rtt.h"
#include "exception.h"
#include "wd_rtt_transport.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#endif
#include <string.h>
#include "wd_probe_state.h"
#include "wd_recovery.h"

extern adiv5_access_port_s *wd_rtt_memory_open(void);
static target_s memory_target;
static adiv5_access_port_s *memory_ap;
static target_s *bound_debug_target;
static bool raw_ready, bound, busy, memory_error;
static uint32_t retry_at, bindings, errors;
#include "wd_probe_state.inc"

bool wd_rtt_memory_only_target(target_s *target)
{
    return target && target_is_cortexm(target) && target->driver &&
        strncmp(target->driver, "STM32G43", 8) == 0;
}

static bool in_ram(target_addr64_t address, size_t length)
{
    return address >= 0x20000000U && address <= 0x20008000U &&
        length <= 0x20008000U - address;
}

static void memory_read(target_s *target, void *dest, target_addr64_t address, size_t length)
{
    (void)target;
    /* Only identity/flash-size reads outside SRAM, never CPU debug registers. */
    if (!in_ram(address, length) && !(address == 0xe0042000U && length == 4U) &&
        !(address == 0x1fff75e0U && length == 2U)) {
        memset(dest, 0, length); memory_error = true; return;
    }
    adiv5_mem_read(memory_ap, dest, address, length);
}

static void memory_write(target_s *target, target_addr64_t address, const void *src, size_t length)
{
    (void)target;
    /* RTT data/head/tail only; never flash, peripherals, DHCSR or DEMCR. */
    if (!in_ram(address, length)) { memory_error = true; return; }
    adiv5_mem_write(memory_ap, address, src, length);
}

static bool check_error(target_s *target)
{
    (void)target;
    if (adiv5_dp_error(memory_ap->dp)) memory_error = true;
    return memory_error;
}

void wd_rtt_gdb_changed(void)
{
    /* Called only by the same GDB/SWD task, before the old AP can be freed. */
    bound = raw_ready = false;
    debugger_was_attached = false;
    bound_debug_target = NULL;
    /* Keep the non-owning pointer until the current poll returns: a failed
     * GDB console send can report disconnect from inside poll_rtt(). The next
     * service call always revalidates/rebinds before dereferencing it. */
    rtt_found = false;
    wd_probe_cpu_observed(WD_CPU_UNKNOWN);
    wd_cli_down_abort();
}

static void bind_memory(adiv5_access_port_s *ap)
{
    memory_ap = ap;
    memset(&memory_target, 0, sizeof(memory_target));
    memory_target.mem_read = memory_read;
    memory_target.mem_write = memory_write;
    memory_target.check_error = check_error;
    memory_target.target_options = TOPT_NON_HALTING_MEM_IO;
    uint32_t chip = 0;
    uint16_t flash = 0;
    target_mem32_read(&memory_target, &chip, 0xe0042000U, sizeof(chip));
    target_mem32_read(&memory_target, &flash, 0x1fff75e0U, sizeof(flash));
    if (memory_error || (chip & 0xfffU) != 0x468U || flash != 128U)
        return;
    rtt_found = false;
    rtt_enabled = true;
    rtt_flag_ram = true;
    rtt_ram_start = 0x20000000U;
    rtt_ram_end = 0x20008000U;
    memcpy(rtt_ident, "SEGGER RTT", sizeof("SEGGER RTT"));
    rtt_auto_channel = true;
    rtt_min_poll_ms = rtt_max_poll_ms = rtt_poll_ms = 1U;
    rtt_max_poll_errs = 100U;
    bound = true;
    ++bindings;
    ESP_LOGI("wd_rtt", "Memory-only RTT ready (%s)", bound_debug_target ? "shared debugger AP" : "standalone");
}

void wd_rtt_service(bool gdb_connected)
{
    wd_probe_gdb_link(gdb_connected);
    if (!wd_probe_stream_allowed()) { wd_cli_down_abort(); return; }
    if (busy || !wd_rtt_has_client()) return;
    target_s *debug_target = cur_target ? cur_target : target_list;
    bool shared = gdb_connected && debug_target;
    /* A debugger scan/attach/flash always takes priority. This function is
     * called only BETWEEN complete GDB operations, never from another task. */
    if (shared && (debug_target->flash_mode || !wd_rtt_memory_only_target(debug_target))) return;
    /* Keep an already configured memory AP alive through GDB negotiation.
     * The scan hook invalidates it before GDB first changes SWD state. Never
     * perform a fresh autonomous SWD connection while a debugger is present. */
    if (gdb_connected && !shared && !raw_ready) return;
    uint32_t now = platform_time_ms();
    if ((int32_t)(now - retry_at) < 0) return;
    busy = true;
    memory_error = false;
    TRY (EXCEPTION_ALL) {
        if (shared) {
            adiv5_access_port_s *ap = cortex_ap(debug_target);
            if (!bound || memory_ap != ap || bound_debug_target != debug_target) {
                bound = false;
                bound_debug_target = debug_target;
                bind_memory(ap);
            }
        } else {
            if (!raw_ready) {
                bound = false;
                bound_debug_target = NULL;
                memory_ap = wd_rtt_memory_open();
                raw_ready = memory_ap != NULL;
            }
            if (raw_ready && !bound) bind_memory(memory_ap);
        }
        if (bound) poll_rtt(&memory_target);
    }
    CATCH () {
    default:
        memory_error = true;
        ESP_LOGW("wd_rtt", "Memory-only RTT retry: %s", exception_frame.msg);
        break;
    }
    if (!bound || memory_error || !rtt_enabled) {
        if (memory_error) ++errors;
        bound = raw_ready = false;
        rtt_found = false;
        wd_cli_down_abort();
        retry_at = now + 500U;
    }
    busy = false;
    wd_probe_refresh();
}

bool wd_rtt_service_status(target_s *target, int argc, const char **argv)
{
    (void)target; (void)argc; (void)argv;
    gdb_outf("RTT_AUTO bound=%u standalone=%u bindings=%" PRIu32 " errors=%" PRIu32
        " memory_only=1 cpu_control=0\n", bound, raw_ready && !cur_target, bindings, errors);
    return true;
}
