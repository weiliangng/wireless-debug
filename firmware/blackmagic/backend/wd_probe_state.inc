/* Included by wd_rtt_service.c: only its SWD owner publishes execution state.
 * Network tasks take snapshots; they never inspect/control the target CPU. */
static bool debugger_link, debugger_busy, debugger_was_attached;
static target_s *observed_target;
static wd_cpu_state observed_cpu;
static uint32_t cpu_observed_at;
static wd_probe_snapshot published;
#ifndef WD_RTT_SERVICE_NATIVE_TEST
static portMUX_TYPE state_lock = portMUX_INITIALIZER_UNLOCKED;
#define WD_STATE_ENTER() portENTER_CRITICAL(&state_lock)
#define WD_STATE_EXIT() portEXIT_CRITICAL(&state_lock)
#else
#define WD_STATE_ENTER() ((void)0)
#define WD_STATE_EXIT() ((void)0)
#endif

void wd_probe_get(wd_probe_snapshot *out)
{
    WD_STATE_ENTER(); *out = published; WD_STATE_EXIT();
}

bool wd_probe_stream_allowed(void)
{
    wd_probe_snapshot state; wd_probe_get(&state);
    return !wd_recovery_active() && state.stream_allowed && (uint32_t)(platform_time_ms() - state.observed_ms) < 3000U;
}

bool wd_probe_cli_allowed(void)
{
    wd_probe_snapshot state; wd_probe_get(&state);
    return !wd_recovery_active() && !state.gdb_connected && state.stream_allowed &&
        (uint32_t)(platform_time_ms() - state.observed_ms) < 3000U;
}

void wd_probe_refresh(void)
{
    bool attached = debugger_link && cur_target && cur_target->attached;
    bool flash = debugger_link && cur_target && cur_target->flash_mode;
    wd_cpu_state cpu = attached && observed_target == cur_target ? observed_cpu : WD_CPU_UNKNOWN;
    if (attached && cpu != WD_CPU_UNKNOWN) debugger_was_attached = true;
    bool allowed = !wd_recovery_active() && (!debugger_link || (!debugger_busy && !flash &&
        (attached ? (gdb_target_running && cpu == WD_CPU_RUNNING) : debugger_was_attached)));
    WD_STATE_ENTER();
    bool was_allowed = published.stream_allowed;
    if (published.gdb_connected != debugger_link || published.gdb_attached != attached ||
        published.gdb_busy != debugger_busy || published.cpu != cpu ||
        published.stream_allowed != allowed || published.bound != bound || published.found != rtt_found ||
        published.bindings != bindings || published.errors != errors) ++published.sequence;
    if (!was_allowed && allowed) ++published.resume_epoch;
    published.observed_ms = platform_time_ms();
    published.cpu_observed_ms = cpu_observed_at;
    published.gdb_connected = debugger_link; published.gdb_attached = attached;
    published.gdb_busy = debugger_busy; published.cpu = cpu; published.stream_allowed = allowed;
    published.bound = bound; published.found = rtt_found;
    published.bindings = bindings; published.errors = errors;
    WD_STATE_EXIT();
    if (was_allowed && !allowed) wd_cli_down_abort();
}

void wd_probe_gdb_link(bool connected)
{
    if (debugger_link != connected) {
        debugger_was_attached = false; debugger_busy = false;
        observed_target = NULL; observed_cpu = WD_CPU_UNKNOWN;
    }
    debugger_link = connected; wd_probe_refresh();
    if(connected)wd_recovery_cancel_pending();
}

void wd_probe_debug_busy(bool active)
{
    debugger_busy = active; wd_probe_refresh();
}

void wd_probe_cpu_observed(wd_cpu_state state)
{
    wd_probe_cpu_observed_for(cur_target, state);
}

void wd_probe_cpu_observed_for(void *target, wd_cpu_state state)
{
    /* Attach's existing halt poll happens before cur_target is assigned. */
    observed_target = target; observed_cpu = state; cpu_observed_at=platform_time_ms(); wd_probe_refresh();
}
