/* Explicit reset/run mailbox; never used by autonomous RTT. */
#ifndef WD_RECOVERY_H
#define WD_RECOVERY_H
#include <stdbool.h>
#include <stdint.h>
typedef enum { WD_REC_IDLE, WD_REC_QUEUED, WD_REC_RUNNING, WD_REC_OK,
    WD_REC_BLOCKED, WD_REC_FAILED, WD_REC_UNSUPPORTED } wd_recovery_result;
typedef struct { uint32_t id; wd_recovery_result result; } wd_recovery_snapshot;
bool wd_recovery_active(void);
bool wd_recovery_request(uint32_t id);
void wd_recovery_get(wd_recovery_snapshot *out);
void wd_recovery_cancel_pending(void);
void wd_recovery_process(void);
const char *wd_recovery_name(wd_recovery_result result);
#endif
