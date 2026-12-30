/* Polled by the status network task. CPU operations only enter the SWD mailbox. */
#include "wd_recovery_protocol.h"
static int recovery_listener=-1,recovery_peer=-1;
static uint32_t recovery_peer_at,recovery_peer_id;
static char recovery_input[32],recovery_output[128];
static size_t recovery_input_used,recovery_output_used,recovery_output_sent;
static bool recovery_waiting;
static void wd_recovery_network_start(void)
{
    int fd=socket(AF_INET,SOCK_STREAM,IPPROTO_TCP),one=1;if(fd<0)return;
    setsockopt(fd,SOL_SOCKET,SO_REUSEADDR,&one,sizeof(one));
    struct sockaddr_in addr={.sin_family=AF_INET,.sin_port=htons(19024),.sin_addr.s_addr=htonl(INADDR_ANY)};
    if(bind(fd,(struct sockaddr *)&addr,sizeof(addr))||listen(fd,1)){close(fd);return;}
    fcntl(fd,F_SETFL,O_NONBLOCK);recovery_listener=fd;
}
static void wd_recovery_network_reply(uint32_t id,const char *result)
{
    recovery_output_used=(size_t)snprintf(recovery_output,sizeof(recovery_output),
        "{\"id\":%" PRIu32 ",\"result\":\"%s\"}\n",id,result);
    recovery_output_sent=0;recovery_waiting=false;
}
static void wd_recovery_network_poll(void)
{
    if(recovery_listener<0)return;
    int fd=accept(recovery_listener,NULL,NULL);
    if(fd>=0){
        if(recovery_peer>=0)close(fd);
        else{
            recovery_peer=fd;fcntl(fd,F_SETFL,O_NONBLOCK);
            recovery_peer_at=platform_time_ms();recovery_input_used=0;recovery_peer_id=0;recovery_waiting=false;
            memcpy(recovery_output,WD_RECOVERY_GREETING,sizeof(WD_RECOVERY_GREETING)-1);
            recovery_output_used=sizeof(WD_RECOVERY_GREETING)-1;recovery_output_sent=0;
        }
    }
    if(recovery_peer<0)return;
    bool drop=false;
    char data[32];int n=recv(recovery_peer,data,sizeof(data),MSG_DONTWAIT);
    if(n==0 || (n<0&&errno!=EAGAIN&&errno!=EWOULDBLOCK&&errno!=EINTR))drop=true;
    if(n>0){
        if(recovery_waiting || recovery_peer_id || recovery_input_used+(size_t)n>19U)drop=true;
        else{
            memcpy(recovery_input+recovery_input_used,data,(size_t)n);recovery_input_used+=(size_t)n;
            if(memchr(recovery_input,'\n',recovery_input_used)){
                uint32_t id=0;
                if(!wd_recovery_parse(recovery_input,recovery_input_used,&id))drop=true;
                else{
                    recovery_peer_id=id;
                    if(wd_recovery_request(id))recovery_waiting=true;
                    else wd_recovery_network_reply(id,"blocked");
                }
            }
        }
    }
    if(recovery_waiting){
        wd_recovery_snapshot state;wd_recovery_get(&state);
        if(state.id!=recovery_peer_id)wd_recovery_network_reply(recovery_peer_id,"failed");
        else if(state.result!=WD_REC_QUEUED&&state.result!=WD_REC_RUNNING)
            wd_recovery_network_reply(state.id,wd_recovery_name(state.result));
    }
    if(!drop && recovery_output_sent<recovery_output_used){
        n=send(recovery_peer,recovery_output+recovery_output_sent,recovery_output_used-recovery_output_sent,MSG_DONTWAIT);
        if(n>0)recovery_output_sent+=(size_t)n;
        else if(n==0||(errno!=EAGAIN&&errno!=EWOULDBLOCK&&errno!=EINTR))drop=true;
    }
    if(recovery_peer_id&&!recovery_waiting&&recovery_output_sent==recovery_output_used)drop=true;
    if((uint32_t)(platform_time_ms()-recovery_peer_at)>(recovery_peer_id?15000U:2000U))drop=true;
    if(drop){close(recovery_peer);recovery_peer=-1;}
}
