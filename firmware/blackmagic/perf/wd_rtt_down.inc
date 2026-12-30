/* Checked CLI downlink. Never retry a failed/ambiguous SWD commit.
 * SPDX-License-Identifier: GPL-3.0-or-later */
static rtt_retval_e read_rtt(target_s *const target,const uint32_t i)
{
    if(!wd_probe_cli_allowed()){wd_cli_down_abort();return RTT_IDLE;}
    if(!target || i!=rtt_num_up_chan || !rtt_channel[i].buf_addr || rtt_channel[i].buf_size<2)
        return RTT_IDLE;
    const uint8_t *data;
    uint32_t n=wd_cli_down_peek(&data);
    if(!n)return RTT_IDLE;
    uint32_t head=rtt_channel[i].head,tail=rtt_channel[i].tail,size=rtt_channel[i].buf_size;
    if(head>=size||tail>=size){wd_cli_down_abort();return RTT_ERR;}
    uint32_t free=(tail+size-head-1u)%size;
    if(n>free)n=free;
    if(!n)return RTT_IDLE;
    uint32_t first=size-head;if(first>n)first=n;
    if(target_mem32_write(target,rtt_channel[i].buf_addr+head,data,first) ||
       (n>first && target_mem32_write(target,rtt_channel[i].buf_addr,data+first,n-first))) {
        wd_cli_down_abort();return RTT_ERR;
    }
    head=(head+n)%size;
    if(target_mem32_write(target,rtt_cbaddr+24u+i*24u+12u,&head,sizeof head)){
        wd_cli_down_abort();return RTT_ERR;
    }
    wd_cli_down_consume(n);rtt_channel[i].head=head;return RTT_OK;
}
