/* Compile the actual autonomous service against an instrumented memory bus. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
typedef uint64_t target_addr64_t;
typedef struct {int unused;} adiv5_debug_port_s;
typedef struct {adiv5_debug_port_s *dp;} adiv5_access_port_s;
typedef struct target target_s;
struct target {
    void (*mem_read)(target_s *,void *,target_addr64_t,size_t);
    void (*mem_write)(target_s *,target_addr64_t,const void *,size_t);
    bool (*check_error)(target_s *);
    uint32_t target_options;
    const char *driver;
    bool flash_mode;
    bool attached;
};
#define TOPT_NON_HALTING_MEM_IO (1u<<30)
#define EXCEPTION_ALL 0
#define TRY(mask) if (true)
#define CATCH() if (false) switch (0)
#define ESP_LOGI(...) ((void)0)
#define ESP_LOGW(...) ((void)0)
#define WD_RTT_SERVICE_NATIVE_TEST
static struct {const char *msg;} exception_frame;
static target_s *cur_target, *target_list;
static bool gdb_target_running;
static adiv5_debug_port_s dp;
static adiv5_access_port_s raw_ap={&dp},debug_ap={&dp};
static uint32_t tick=1000, opens,polls,bus_reads,bus_writes,aborts;
static bool client=true, core_halted, invalid_write, invalid_read, bus_error;
bool wd_recovery_active(void){return false;}
void wd_recovery_cancel_pending(void){}
static uint32_t chip_id=0x468;
static bool rtt_found,rtt_enabled,rtt_flag_ram,rtt_auto_channel;
static uint32_t rtt_ram_start,rtt_ram_end,rtt_min_poll_ms,rtt_max_poll_ms,rtt_poll_ms,rtt_max_poll_errs;
static char rtt_ident[16];
static bool wd_rtt_has_client(void){return client;}
static void wd_cli_down_abort(void){++aborts;}
static uint32_t platform_time_ms(void){return tick;}
static bool target_is_cortexm(const target_s *target){return target!=NULL;}
static adiv5_access_port_s *cortex_ap(target_s *target){(void)target;return &debug_ap;}
static uint32_t adiv5_dp_error(adiv5_debug_port_s *port){(void)port;return bus_error;}
static void gdb_outf(const char *format,...){(void)format;}
adiv5_access_port_s *wd_rtt_memory_open(void){++opens;return &raw_ap;}
static void adiv5_mem_read(adiv5_access_port_s *ap,void *dest,target_addr64_t address,size_t size){
    (void)ap;++bus_reads;memset(dest,0,size);
    if(address==0xe0042000u){assert(size==4);memcpy(dest,&chip_id,4);}
    else if(address==0x1fff75e0u){uint16_t capacity=128;assert(size==2);memcpy(dest,&capacity,2);}
    else assert(address>=0x20000000u && address+size<=0x20008000u);
}
static void adiv5_mem_write(adiv5_access_port_s *ap,target_addr64_t address,const void *src,size_t size){
    (void)ap;(void)src;assert(address>=0x20000000u && address+size<=0x20008000u);++bus_writes;
}
static bool target_mem32_read(target_s *target,void *dest,uint32_t address,size_t size){
    target->mem_read(target,dest,address,size);return target->check_error(target);
}
static void poll_rtt(target_s *target){
    ++polls;assert(target->target_options&TOPT_NON_HALTING_MEM_IO);
    uint32_t value=0;
    target->mem_read(target,&value,invalid_read?0xe000edf0u:0x20000000u,4);
    if(invalid_write){
        target->mem_write(target,0xe000edf0u,&value,4); /* DHCSR */
        target->mem_write(target,0xe000edfcu,&value,4); /* DEMCR */
        target->mem_write(target,0x08000000u,&value,4); /* flash */
        target->mem_write(target,UINT64_MAX-1u,&value,4); /* overflow */
    } else target->mem_write(target,0x20001000u,&value,4);
}
#include "../firmware/blackmagic/backend/wd_rtt_service.c"
int main(void){
    (void)exception_frame;(void)wd_rtt_service_status;
    client=false;wd_rtt_service(false);assert(!opens&&!polls);
    client=true;wd_rtt_service(true);assert(!opens&&!polls); /* debugger hasn't attached */
    wd_rtt_service(false);assert(opens==1&&polls==1&&bus_writes==1&&bound);
    assert(!core_halted&&rtt_enabled&&rtt_ram_end==0x20008000u);
    assert(wd_probe_cli_allowed());
    wd_rtt_service(true);assert(opens==1&&polls==1&&!core_halted); /* GDB owns negotiation */
    target_s debugger={0};debugger.driver="STM32G43";debugger.attached=true;cur_target=&debugger;
    wd_rtt_gdb_changed();core_halted=true;
    gdb_target_running=true; /* Attach uses this as a polling flag, not proof of run. */
    wd_rtt_service(true);assert(polls==1&&!wd_probe_stream_allowed());
    /* Existing attach poll can precede cur_target assignment. */
    cur_target=NULL;wd_probe_cpu_observed_for(&debugger,WD_CPU_HALTED);
    cur_target=&debugger;gdb_target_running=false;wd_probe_refresh();
    wd_rtt_service(true);assert(opens==1&&polls==1&&core_halted&&!wd_probe_stream_allowed());
    wd_probe_snapshot observed;wd_probe_get(&observed);
    assert(observed.gdb_attached&&observed.cpu==WD_CPU_HALTED);
    gdb_target_running=true;core_halted=false;
    wd_probe_cpu_observed(WD_CPU_RUNNING);
    wd_rtt_service(true);assert(opens==1&&polls==2&&memory_ap==&debug_ap&&!core_halted);
    assert(wd_probe_stream_allowed()&&!wd_probe_cli_allowed());
    wd_probe_debug_busy(true);wd_rtt_service(true);assert(polls==2&&!wd_probe_stream_allowed());
    wd_probe_debug_busy(false);
    gdb_target_running=false;core_halted=true;
    wd_probe_cpu_observed(WD_CPU_HALTED);
    wd_rtt_service(true);assert(polls==2&&core_halted&&!wd_probe_stream_allowed());
    gdb_target_running=true;core_halted=false;
    wd_probe_cpu_observed(WD_CPU_RUNNING);
    cur_target=NULL;target_list=&debugger;
    debugger.attached=false;
    wd_rtt_service(true);assert(opens==1&&polls==3&&memory_ap==&debug_ap&&!core_halted);
    wd_probe_get(&observed);assert(!observed.gdb_attached&&observed.cpu==WD_CPU_UNKNOWN);
    assert(wd_probe_stream_allowed()&&!wd_probe_cli_allowed()); /* Open detached GDB still owns CLI exclusion. */
    cur_target=&debugger;target_list=NULL;
    debugger.attached=true;
    debugger.flash_mode=true;wd_rtt_service(true);assert(polls==3&&!core_halted);
    debugger.flash_mode=false;debugger.driver="STM32F4";wd_rtt_service(true);assert(polls==3);
    debugger.driver="STM32G43";
    uint32_t before=bus_writes;invalid_write=true;wd_rtt_service(true);
    assert(bus_writes==before&&!core_halted&&!bound&&errors==1);
    wd_rtt_service(true);assert(polls==4); /* back off after failed read/write */
    tick+=501;invalid_write=false;invalid_read=true;before=bus_reads;
    wd_rtt_service(true);assert(bus_reads==before+2&&!bound&&errors==2&&!core_halted);
    tick+=501;invalid_read=false;chip_id=0x413;wd_rtt_service(true);assert(polls==5&&!bound);
    tick+=501;chip_id=0x468;bus_error=true;wd_rtt_service(true);assert(polls==5&&!bound);
    tick+=501;bus_error=false;cur_target=NULL;wd_rtt_gdb_changed();
    wd_rtt_service(false);assert(bound&&opens==2&&polls==6&&!core_halted);
    tick+=3001;assert(!wd_probe_stream_allowed()); /* stale SWD owner fails closed */
    wd_rtt_service(false);assert(wd_probe_stream_allowed()&&!core_halted);
    puts("PASS autonomous RTT, debugger coexistence, halt preservation, flash exclusion and memory guards");
    return 0;
}
