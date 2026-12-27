#ifndef WD_SEGGER_RTT_CONF_H
#define WD_SEGGER_RTT_CONF_H
/* Local-memory bench harness uses SEGGER only on the GDB task. SCV2 will
 * require an ARM-specific lock configuration when integrated there. */
#define RTT_USE_ASM 0
#define SEGGER_RTT_MAX_NUM_UP_BUFFERS 2
#define SEGGER_RTT_MAX_NUM_DOWN_BUFFERS 1
#define SEGGER_RTT_BUFFER_SIZE_UP 1024
#define SEGGER_RTT_BUFFER_SIZE_DOWN 16
#define SEGGER_RTT_LOCK() do {} while (0)
#define SEGGER_RTT_UNLOCK() do {} while (0)
#endif
