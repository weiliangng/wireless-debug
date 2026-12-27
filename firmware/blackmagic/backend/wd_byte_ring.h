/* Single producer/single consumer storage. Caller supplies synchronization.
 * SPDX-License-Identifier: GPL-3.0-or-later */
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#define WD_RING_CAPACITY 65536U
typedef struct {
    uint32_t head, tail;
    uint8_t bytes[WD_RING_CAPACITY];
} wd_byte_ring;
static inline uint32_t wd_ring_used(const wd_byte_ring *ring)
{
    return ring->head - ring->tail;
}
static inline uint32_t wd_ring_free(const wd_byte_ring *ring)
{
    return WD_RING_CAPACITY - wd_ring_used(ring);
}
static inline bool wd_ring_write(wd_byte_ring *ring, const void *data, uint32_t count)
{
    if (count > wd_ring_free(ring)) return false;
    uint32_t at = ring->head & (WD_RING_CAPACITY - 1U);
    uint32_t first = WD_RING_CAPACITY - at;
    if (first > count) first = count;
    memcpy(ring->bytes + at, data, first);
    memcpy(ring->bytes, (const uint8_t *)data + first, count - first);
    ring->head += count;
    return true;
}
static inline uint32_t wd_ring_peek(wd_byte_ring *ring, const uint8_t **data)
{
    uint32_t at = ring->tail & (WD_RING_CAPACITY - 1U);
    uint32_t count = wd_ring_used(ring);
    if (count > WD_RING_CAPACITY - at) count = WD_RING_CAPACITY - at;
    *data = ring->bytes + at;
    return count;
}
static inline bool wd_ring_consume(wd_byte_ring *ring, uint32_t count)
{
    if (count > wd_ring_used(ring)) return false;
    ring->tail += count;
    return true;
}
