#ifndef WD_RTT_TRANSPORT_H
#define WD_RTT_TRANSPORT_H
#include <stdint.h>
#include "target.h"
#include "wd_probe_state.h"
#include "wd_recovery.h"
void rtt_transport_start(void);
bool wd_rtt_has_client(void);
bool wd_cli_has_client(void);
void wd_rtt_service(bool gdb_connected);
bool wd_rtt_memory_only_target(target_s *target);
void wd_rtt_gdb_changed(void);
char wd_gdb_getchar_idle(void);
bool wd_rtt_service_status(target_s *, int, const char **);
uint32_t wd_rtt_dropped_chunks(void);
uint32_t wd_rtt_available(void);
bool wd_rtt_transport_status(target_s *, int, const char **);
void wd_cli_start(void);
uint32_t wd_cli_available(void);
uint32_t wd_cli_write(const char *, uint32_t);
uint32_t wd_cli_down_peek(const uint8_t **);
void wd_cli_down_consume(uint32_t);
void wd_cli_down_abort(void);
bool wd_cli_status(target_s *, int, const char **);
#endif
