/* Included by native_perf.c: exercise the actual SWD CLI downlink overlay. */
#include "../firmware/blackmagic/backend/rtt_cli_protocol.h"
typedef struct {int unused;} target_s;
typedef enum {RTT_IDLE,RTT_OK,RTT_ERR} rtt_retval_e;
static struct {uint32_t buf_addr,buf_size,head,tail;} rtt_channel[3];
static uint32_t rtt_num_up_chan=2,rtt_cbaddr=0x1000;
static uint8_t cli_pending[RTT_CLI_MAX_REQUEST],cli_target[64];
static uint32_t cli_at,cli_length,cli_errors,cli_writes,cli_fail_write;
static bool cli_ack_lost;
static bool cli_allowed=true;
static bool wd_probe_cli_allowed(void){return cli_allowed;}
static uint32_t wd_cli_down_peek(const uint8_t **data){*data=cli_pending+cli_at;return cli_length-cli_at;}
static void wd_cli_down_consume(uint32_t n){cli_at+=n;}
static void wd_cli_down_abort(void){cli_at=cli_length;++cli_errors;}
static int target_mem32_write(target_s *target,uint32_t memaddr,const void *data,size_t size){
    (void)target;++cli_writes;
    if(cli_writes==cli_fail_write&&!cli_ack_lost)return 1;
    if(memaddr==rtt_cbaddr+24+2*24+12){assert(size==4);memcpy(&rtt_channel[2].head,data,4);}
    else {assert(memaddr>=0x2000&&memaddr+size<=0x2040);memcpy(cli_target+memaddr-0x2000,data,size);}
    return cli_writes==cli_fail_write?1:0;
}
#include "../firmware/blackmagic/perf/wd_rtt_down.inc"
static void cli_setup(void){
    memset(rtt_channel,0,sizeof rtt_channel);memset(cli_target,0,sizeof cli_target);
    rtt_channel[2].buf_addr=0x2000;rtt_channel[2].buf_size=64;
    cli_at=cli_errors=cli_writes=cli_fail_write=0;cli_ack_lost=false;
    cli_allowed=true;
    cli_pending[0]=0x18;cli_pending[1]=119;rtt_cli_put_u32(cli_pending+2,123);
    memset(cli_pending+6,'x',119);
    rtt_cli_put_u32(cli_pending+125,~rtt_cli_crc_update(0xffffffffu,cli_pending+1,124));
    cli_length=sizeof cli_pending;
}
static void cli_tests(void){
    target_s blocked_target={0};cli_setup();cli_allowed=false;
    assert(read_rtt(&blocked_target,2)==RTT_IDLE&&cli_writes==0&&cli_at==cli_length);
    target_s target={0};cli_setup();rtt_cli_decoder decoder={0};unsigned commands=0;
    while(cli_at<cli_length){
        assert(read_rtt(&target,2)==RTT_OK);
        /* A target consumes in 13-byte chunks, exercising both ring wraps. */
        unsigned n=0;
        while(rtt_channel[2].tail!=rtt_channel[2].head&&n++<13){
            int frame=rtt_cli_feed(&decoder,cli_target[rtt_channel[2].tail]);
            if(frame==1)++commands;
            assert(frame>=0);rtt_channel[2].tail=(rtt_channel[2].tail+1)%64;
        }
    }
    while(rtt_channel[2].tail!=rtt_channel[2].head){
        int frame=rtt_cli_feed(&decoder,cli_target[rtt_channel[2].tail]);if(frame==1)++commands;
        assert(frame>=0);rtt_channel[2].tail=(rtt_channel[2].tail+1)%64;
    }
    assert(commands==1&&cli_errors==0);
    for(unsigned failure=1;failure<=2;failure++){
        cli_setup();cli_fail_write=failure;
        assert(read_rtt(&target,2)==RTT_ERR);assert(cli_errors==1);
        unsigned before=cli_writes;
        assert(read_rtt(&target,2)==RTT_IDLE);assert(cli_writes==before);
    }
    /* Head write reached hardware but its ACK was lost: never replay it. */
    cli_setup();cli_fail_write=2;cli_ack_lost=true;
    assert(read_rtt(&target,2)==RTT_ERR&&rtt_channel[2].head==63);
    unsigned before=cli_writes;assert(read_rtt(&target,2)==RTT_IDLE&&cli_writes==before);
    puts("PASS CLI checked frame, wrap, partial buffers, failed writes and no ambiguous-commit replay");
}
