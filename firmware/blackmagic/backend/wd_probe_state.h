/* Read-only execution-state publication. SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef WD_PROBE_STATE_H
#define WD_PROBE_STATE_H
#include <stdbool.h>
#include <stdint.h>
typedef enum { WD_CPU_UNKNOWN, WD_CPU_RUNNING, WD_CPU_HALTED } wd_cpu_state;
typedef struct {
    uint32_t sequence, observed_ms, cpu_observed_ms, resume_epoch, bindings, errors;
    bool gdb_connected, gdb_attached, gdb_busy, stream_allowed, bound, found;
    wd_cpu_state cpu;
} wd_probe_snapshot;
void wd_probe_gdb_link(bool connected);
void wd_probe_debug_busy(bool busy);
void wd_probe_cpu_observed(wd_cpu_state state);
void wd_probe_cpu_observed_for(void *target, wd_cpu_state state);
void wd_probe_refresh(void);
void wd_probe_get(wd_probe_snapshot *out);
bool wd_probe_stream_allowed(void);
bool wd_probe_cli_allowed(void);
void wd_probe_status_start(void);
uint32_t wd_cli_blocked_count(void);
#endif
