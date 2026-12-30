/* User-requested recovery, serialized with GDB on its SWD task.
 * SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef WD_RECOVERY_NATIVE_TEST
#include "general.h"
#include "platform.h"
#include "target_internal.h"
#include "cortex.h"
#include "cortexm.h"
#include "exception.h"
#include "wd_rtt_transport.h"
#include "freertos/FreeRTOS.h"
#endif
#include "wd_probe_state.h"
#include "wd_recovery.h"
static wd_recovery_snapshot recovery;
#ifndef WD_RECOVERY_NATIVE_TEST
static portMUX_TYPE recovery_lock=portMUX_INITIALIZER_UNLOCKED;
#define REC_ENTER() portENTER_CRITICAL(&recovery_lock)
#define REC_EXIT() portEXIT_CRITICAL(&recovery_lock)
#else
#define REC_ENTER() ((void)0)
#define REC_EXIT() ((void)0)
#endif
const char *wd_recovery_name(wd_recovery_result result)
{
    static const char *names[]={"idle","queued","running","ok","blocked","failed","unsupported"};
    return (unsigned)result<sizeof(names)/sizeof(names[0])?names[result]:"failed";
}
void wd_recovery_get(wd_recovery_snapshot *out){REC_ENTER();*out=recovery;REC_EXIT();}
bool wd_recovery_active(void){wd_recovery_snapshot s;wd_recovery_get(&s);return s.result==WD_REC_QUEUED||s.result==WD_REC_RUNNING;}
bool wd_recovery_request(uint32_t id)
{
    bool accepted=false;wd_probe_snapshot state;
    REC_ENTER();
    wd_probe_get(&state);
    if(id && !state.gdb_connected && !state.gdb_busy &&
       (uint32_t)(platform_time_ms()-state.observed_ms)<3000U &&
       recovery.result!=WD_REC_QUEUED && recovery.result!=WD_REC_RUNNING && id!=recovery.id){
        recovery=(wd_recovery_snapshot){id,WD_REC_QUEUED};accepted=true;
    }
    REC_EXIT();return accepted;
}
void wd_recovery_cancel_pending(void)
{
    REC_ENTER();if(recovery.result==WD_REC_QUEUED)recovery.result=WD_REC_BLOCKED;REC_EXIT();
}
extern adiv5_access_port_s *wd_rtt_memory_open(void);
void wd_recovery_process(void)
{
    wd_probe_snapshot state;wd_probe_get(&state);
    REC_ENTER();
    if(recovery.result!=WD_REC_QUEUED){REC_EXIT();return;}
    if(state.gdb_connected || state.gdb_busy){recovery.result=WD_REC_BLOCKED;REC_EXIT();return;}
    recovery.result=WD_REC_RUNNING;REC_EXIT();
    wd_probe_refresh();wd_rtt_gdb_changed();
    volatile wd_recovery_result result=WD_REC_FAILED;
    {TRY(EXCEPTION_ALL){
        /* Revalidate the actual chip before full BMD discovery can halt it. */
        adiv5_access_port_s *ap=wd_rtt_memory_open();
        if(ap){
            uint32_t chip=0;uint16_t flash=0;
            adiv5_mem_read(ap,&chip,0xe0042000U,sizeof(chip));
            adiv5_mem_read(ap,&flash,0x1fff75e0U,sizeof(flash));
            if(!adiv5_dp_error(ap->dp)){
                result=WD_REC_UNSUPPORTED;
                if((chip&0xfffU)==0x468U && flash==128U){
                    result=WD_REC_FAILED;
                    platform_max_frequency_set(4000000U);
                    if(adiv5_swd_scan() && target_list && !target_list->next &&
                       wd_rtt_memory_only_target(target_list)){
                        target_s *target=target_attach_n(1,NULL);
                        if(target){
                            const char *args[]={"vector_catch","disable","reset"};
                            if(!target_command(target,3,args)){
                                /* Detach restores this saved DEMCR. Preserve other bits,
                                 * but do not restore a stale reset catch after recovery. */
                                cortex_ap(target)->ap_cortexm_demcr &= ~CORTEXM_DEMCR_VC_CORERESET;
                                target_reset(target);
                                if(!target_check_error(target)){
                                    target_detach(target);
                                    if(!target_check_error(target))result=WD_REC_OK;
                                }
                            }
                        }
                    }
                }
            }
        }
    }CATCH(){default:result=WD_REC_FAILED;break;}}
    /* BMD cleanup is bounded by its existing SWD timeouts. A failed operation
     * has unknown CPU outcome; never schedule a retry or erase/program flash. */
    {TRY(EXCEPTION_ALL){target_list_free();}CATCH(){default:result=WD_REC_FAILED;break;}}
    wd_rtt_gdb_changed();
    REC_ENTER();recovery.result=result;REC_EXIT();wd_probe_refresh();
}
