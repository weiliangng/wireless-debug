/* Bench harness using actual SEGGER RTT and BMD reader, with a local-memory
 * target adapter instead of SWD. SPDX-License-Identifier: GPL-3.0-or-later */
#include "general.h"
#include "target.h"
#include "target/target_internal.h"
#include "gdb_packet.h"
#include "gdb_main.h"
#include "rtt.h"
#include "rtt_if.h"
#include "wd_rtt_transport.h"
#include "SEGGER_RTT.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "test_fixture.h"

extern int wireless_debug_rtt_init(void);
extern unsigned wireless_debug_rtt_record(const char *,size_t);
static bool memory_error;
static bool in_region(uint64_t addr,size_t len,const void *ptr,size_t size) {
    uint64_t begin=(uintptr_t)ptr;
    return addr>=begin && addr-begin<=size && len<=size-(size_t)(addr-begin);
}
static bool allowed(uint64_t addr,size_t len) {
    if (in_region(addr,len,&_SEGGER_RTT,sizeof(_SEGGER_RTT))) return true;
    for (unsigned i=0;i<2;i++) {
        if (in_region(addr,len,_SEGGER_RTT.aUp[i].pBuffer,_SEGGER_RTT.aUp[i].SizeOfBuffer)) return true;
    }
    return false;
}
static void read_memory(target_s *t,void *dest,target_addr64_t src,size_t len) {
    (void)t;
    if (!allowed(src,len)) {memory_error=true;memset(dest,0,len);return;}
    memcpy(dest,(void*)(uintptr_t)src,len);
}
static void write_memory(target_s *t,target_addr64_t dest,const void *src,size_t len) {
    (void)t;
    if (!allowed(dest,len)) {memory_error=true;return;}
    memcpy((void*)(uintptr_t)dest,src,len);
}
static bool check_error(target_s *t) {(void)t;bool value=memory_error;memory_error=false;return value;}

bool wd_rtt_selftest(target_s *target,int argc,const char **argv) {
    (void)argc;(void)argv;
    if (target || cur_target) {gdb_out("Self-test requires no attached target\n");return false;}
    SEGGER_RTT_Init();
    if (wireless_debug_rtt_init()!=0) return false;
    // Exact identifier search is restricted to this one local control block.
    target_ram_s ram={.start=(uintptr_t)&_SEGGER_RTT,.length=sizeof(_SEGGER_RTT)};
    target_s local={.ram=&ram,.mem_read=read_memory,.mem_write=write_memory,.check_error=check_error,
        .target_options=TOPT_NON_HALTING_MEM_IO};
    rtt_found=false; rtt_enabled=true; rtt_auto_channel=false;
    memset(rtt_channel_enabled,0,sizeof(rtt_channel_enabled));
    rtt_channel_enabled[1]=true;
    rtt_flag_ram=true; rtt_ram_start=(uintptr_t)&_SEGGER_RTT;
    rtt_ram_end=rtt_ram_start+sizeof(_SEGGER_RTT);
    strcpy(rtt_ident,"SEGGER RTT");
    uint32_t before=wd_rtt_dropped_chunks();
    unsigned written=0;
    for (unsigned n=0;n<20;n++) {
        if (wireless_debug_rtt_record(TEST_RECORD,strlen(TEST_RECORD))==strlen(TEST_RECORD)) ++written;
        for (unsigned tick=0;tick<10;tick++) {
            poll_rtt(&local);
            vTaskDelay(pdMS_TO_TICKS(10)>0 ? pdMS_TO_TICKS(10) : 1);
        }
    }
    bool found=rtt_found;
    bool drained=_SEGGER_RTT.aUp[1].WrOff==_SEGGER_RTT.aUp[1].RdOff;
    rtt_enabled=false; rtt_found=false; rtt_flag_ram=false; rtt_auto_channel=true;
    rtt_ident[0]='\0';
    gdb_outf("LOCAL_MEMORY_SELFTEST SEGGER/BMD found=%u written=%u drained=%u transport_drops=%" PRIu32 " SWD=UNTESTED\n",
        found,written,drained,wd_rtt_dropped_chunks()-before);
    return found && written==20 && drained;
}
