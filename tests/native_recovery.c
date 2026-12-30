#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define WD_RECOVERY_NATIVE_TEST
#define EXCEPTION_ALL 0
#define TRY(mask) if(true)
#define CATCH() if(false) switch(0)
#define CORTEXM_DEMCR_VC_CORERESET 1U
typedef struct {int unused;} adiv5_debug_port_s;
typedef struct {adiv5_debug_port_s *dp;uint32_t ap_cortexm_demcr;} adiv5_access_port_s;
typedef struct mock_target {struct mock_target *next;} target_s;
#include "../firmware/blackmagic/backend/wd_probe_state.h"
#include "../firmware/blackmagic/backend/wd_recovery.h"
#include "../firmware/blackmagic/backend/wd_recovery_protocol.h"
static wd_probe_snapshot published;
static target_s mock_target,*target_list;
static adiv5_debug_port_s dp;
static adiv5_access_port_s mock_ap={&dp,0x401};
static unsigned tick=1000,opens,scans,resets,detaches,invalidations;
static bool halted=true,bus_error,scan_ok=true,attach_ok=true;
static uint32_t mock_chip=0x468;
static uint32_t platform_time_ms(void){return tick;}
void wd_probe_get(wd_probe_snapshot *out){*out=published;}
void wd_probe_refresh(void){published.observed_ms=tick;}
static void wd_rtt_gdb_changed(void){++invalidations;}
adiv5_access_port_s *wd_rtt_memory_open(void){++opens;return &mock_ap;}
static void adiv5_mem_read(adiv5_access_port_s *port,void *dest,uint32_t address,size_t size){
    (void)port;if(address==0xe0042000u){assert(size==4);memcpy(dest,&mock_chip,4);}
    else{uint16_t capacity=128;assert(address==0x1fff75e0u&&size==2);memcpy(dest,&capacity,2);}
}
static uint32_t adiv5_dp_error(adiv5_debug_port_s *port){(void)port;return bus_error;}
static void platform_max_frequency_set(uint32_t hz){assert(hz==4000000u);}
static bool adiv5_swd_scan(void){++scans;target_list=scan_ok?&mock_target:NULL;return scan_ok;}
static bool wd_rtt_memory_only_target(target_s *t){return t==&mock_target;}
static target_s *target_attach_n(size_t index,void *controller){assert(index==1&&!controller);return attach_ok?&mock_target:NULL;}
static int target_command(target_s *t,int argc,const char *argv[]){assert(t==&mock_target&&argc==3&&!strcmp(argv[2],"reset"));return 0;}
static adiv5_access_port_s *cortex_ap(target_s *t){assert(t==&mock_target);return &mock_ap;}
static void target_reset(target_s *t){assert(t==&mock_target);++resets;halted=true;}
static bool target_check_error(target_s *t){(void)t;return bus_error;}
static void target_detach(target_s *t){assert(t==&mock_target);++detaches;halted=false;}
static void target_list_free(void){target_list=NULL;}
#include "../firmware/blackmagic/backend/wd_recovery.c"
int main(void){
    uint32_t id=0;assert(wd_recovery_parse("RESET_RUN 12AB00ff\n",19,&id)&&id==0x12ab00ff);
    assert(!wd_recovery_parse("RESET_RUN 00000000\n",19,&id));
    assert(!wd_recovery_parse("RESET_RUN 12AB00gF\n",19,&id));
    assert(!wd_recovery_parse("RESET_RUN 12AB00FF\nX",20,&id));
    assert(!wd_recovery_parse("RESET_RUN 12AB00FF",18,&id));
    published.observed_ms=tick;published.gdb_connected=true;
    assert(!wd_recovery_request(1)&&!opens);
    published.gdb_connected=false;assert(wd_recovery_request(1));
    published.gdb_connected=true;wd_recovery_cancel_pending();wd_recovery_process();
    assert(!opens&&recovery.result==WD_REC_BLOCKED&&halted);
    published.gdb_connected=false;assert(wd_recovery_request(2));
    published.gdb_connected=true;wd_recovery_process();assert(!opens&&recovery.result==WD_REC_BLOCKED);
    published.gdb_connected=false;assert(wd_recovery_request(3));wd_recovery_process();
    assert(resets==1&&detaches==1&&!halted&&!wd_recovery_active());
    assert(recovery.result==WD_REC_OK&&!(mock_ap.ap_cortexm_demcr&1u)&&invalidations==2);
    assert(!wd_recovery_request(3));wd_recovery_process();assert(resets==1);
    mock_chip=0x413;assert(wd_recovery_request(4));wd_recovery_process();
    assert(recovery.result==WD_REC_UNSUPPORTED&&scans==1&&resets==1);
    mock_chip=0x468;attach_ok=false;assert(wd_recovery_request(5));wd_recovery_process();
    assert(recovery.result==WD_REC_FAILED&&resets==1);
    tick+=3001;assert(!wd_recovery_request(6));
    puts("PASS recovery: GDB exclusion, takeover race, stale status, one shot, mock_chip guard and reset/run");
}
