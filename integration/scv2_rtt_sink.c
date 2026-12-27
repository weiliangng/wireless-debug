/* Optional target integration template, not part of the ESP32 test image.
 * Supply SEGGER_RTT.h and its implementation under their own license.
 * Call init once before telemetry starts. Only the telemetry task writes here.
 * Built against the vendored real SEGGER implementation by the ESP32 bench.
 * Not yet built or tested in the SCV2 ARM firmware.
 */
#include "SEGGER_RTT.h"
#include <stddef.h>

static char wireless_debug_buffer[2048];
static int wireless_debug_ready;
static unsigned wireless_debug_drops;

int wireless_debug_rtt_init(void) {
    int result = SEGGER_RTT_ConfigUpBuffer(1, "SCV2 telemetry",
        wireless_debug_buffer, sizeof wireless_debug_buffer,
        SEGGER_RTT_MODE_NO_BLOCK_SKIP);
    wireless_debug_ready = (result == 0);
    return result;
}

/* Pass one existing complete LF-terminated record, with no schema changes.
 * Channel 1 must also be selected by the future probe RTT backend.
 */
unsigned wireless_debug_rtt_record(const char *record, size_t length) {
    if (!wireless_debug_ready || !record || !length || length > 639 ||
        record[length - 1] != '\n') {
        ++wireless_debug_drops;
        return 0;
    }
    unsigned written = SEGGER_RTT_Write(1, record, (unsigned)length);
    if (written != length) ++wireless_debug_drops;
    return written;
}

unsigned wireless_debug_rtt_drop_count(void) { return wireless_debug_drops; }
