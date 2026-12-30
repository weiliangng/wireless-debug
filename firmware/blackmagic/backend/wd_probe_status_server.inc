/* Read-only JSON status on TCP 19023. No incoming command is accepted. */
#include "wd_recovery_server.inc"
typedef struct {
    int fd;
    char line[1024];
    uint32_t length, sent, sequence, last_progress;
} wd_status_peer;
#define WD_STATUS_PEER_LIMIT 2U
static wd_status_peer status_peers[WD_STATUS_PEER_LIMIT];

static uint32_t wd_status_line(char *line, size_t capacity, const wd_probe_snapshot *state)
{
    portENTER_CRITICAL(&lock);
    uint32_t used = wd_ring_used(&ring), stale = stalled_disconnects, peers = connections;
    uint64_t bytes = sent_bytes;
    portEXIT_CRITICAL(&lock);
    const char *cpu = state->cpu == WD_CPU_RUNNING ? "running" :
        state->cpu == WD_CPU_HALTED ? "halted" : "unknown";
    uint32_t now = platform_time_ms();
    wd_recovery_snapshot rec;wd_recovery_get(&rec);
    bool recovering=rec.result==WD_REC_QUEUED||rec.result==WD_REC_RUNNING;
    char cpu_age[16];
    if(state->cpu==WD_CPU_UNKNOWN) memcpy(cpu_age,"null",5);
    else snprintf(cpu_age,sizeof(cpu_age),"%" PRIu32,now-state->cpu_observed_ms);
    int count = snprintf(line, capacity,
        "{\"protocol\":\"WD-STATUS/1\",\"firmware\":\"%s\",\"uptime_ms\":%" PRIu32
        ",\"sequence\":%" PRIu32 ",\"state_age_ms\":%" PRIu32 ",\"resume_epoch\":%" PRIu32
        ",\"gdb_connected\":%s,\"gdb_attached\":%s,\"gdb_busy\":%s,\"cpu_state\":\"%s\""
        ",\"cpu_observed_age_ms\":%s"
        ",\"stream_allowed\":%s,\"cli_allowed\":%s,\"rtt_bound\":%s,\"rtt_found\":%s,\"rtt_errors\":%" PRIu32
        ",\"buffered_bytes\":%" PRIu32 ",\"stalled_disconnects\":%" PRIu32
        ",\"telemetry_connections\":%" PRIu32 ",\"telemetry_sent\":%" PRIu64
        ",\"cli_blocked\":%" PRIu32
        ",\"recovery_supported\":%s,\"recovery_busy\":%s,\"recovery_id\":%" PRIu32 ",\"recovery_result\":\"%s\"}\n",
        BMD_ESP32_GIT_VERSION, now, state->sequence, now-state->observed_ms, state->resume_epoch,
        state->gdb_connected?"true":"false", state->gdb_attached?"true":"false",
        state->gdb_busy?"true":"false", cpu, cpu_age,
        !recovering && state->stream_allowed && (uint32_t)(now-state->observed_ms)<3000U ? "true":"false",
        !recovering && !state->gdb_connected && state->stream_allowed && (uint32_t)(now-state->observed_ms)<3000U ? "true":"false",
        state->bound?"true":"false", state->found?"true":"false", state->errors,
        used, stale, peers, bytes, wd_cli_blocked_count(),recovery_listener>=0?"true":"false",
        recovering?"true":"false",rec.id,wd_recovery_name(rec.result));
    return count > 0 && (size_t)count < capacity ? (uint32_t)count : 0;
}

static void wd_status_server(void *arg)
{
    (void)arg;
    int listener=socket(AF_INET,SOCK_STREAM,IPPROTO_TCP), one=1;
    if(listener<0){vTaskDelete(NULL);return;}
    setsockopt(listener,SOL_SOCKET,SO_REUSEADDR,&one,sizeof(one));
    struct sockaddr_in addr={.sin_family=AF_INET,.sin_port=htons(19023),.sin_addr.s_addr=htonl(INADDR_ANY)};
    if(bind(listener,(struct sockaddr *)&addr,sizeof(addr)) || listen(listener,WD_STATUS_PEER_LIMIT)){
        close(listener);vTaskDelete(NULL);return;
    }
    fcntl(listener,F_SETFL,O_NONBLOCK);
    for(unsigned i=0;i<WD_STATUS_PEER_LIMIT;++i)status_peers[i].fd=-1;
    ESP_LOGI("wd_status","Read-only probe state on TCP 19023");
    wd_recovery_network_start();
    for(;;){
        wd_recovery_network_poll();
        int incoming=accept(listener,NULL,NULL);
        if(incoming>=0){
            unsigned i=0;while(i<WD_STATUS_PEER_LIMIT && status_peers[i].fd>=0)++i;
            if(i==WD_STATUS_PEER_LIMIT)close(incoming);
            else{
                status_peers[i]=(wd_status_peer){.fd=incoming,.sequence=UINT32_MAX,.last_progress=platform_time_ms()};
                fcntl(incoming,F_SETFL,O_NONBLOCK);
                setsockopt(incoming,IPPROTO_TCP,TCP_NODELAY,&one,sizeof(one));
            }
        }
        wd_probe_snapshot state;wd_probe_get(&state);
        uint32_t now=platform_time_ms();
        for(unsigned i=0;i<WD_STATUS_PEER_LIMIT;++i){
            wd_status_peer *peer=&status_peers[i];if(peer->fd<0)continue;
            char discard;int n=recv(peer->fd,&discard,1,MSG_DONTWAIT);
            /* Any input is rejected; this is never a control endpoint. */
            bool drop=n>=0 || (errno!=EAGAIN && errno!=EWOULDBLOCK && errno!=EINTR);
            if(!drop && peer->sent==peer->length &&
                (peer->sequence!=state.sequence || (uint32_t)(now-peer->last_progress)>=1000U)){
                peer->length=wd_status_line(peer->line,sizeof(peer->line),&state);
                peer->sent=0;peer->sequence=state.sequence;
            }
            if(!drop && peer->sent<peer->length){
                n=send(peer->fd,peer->line+peer->sent,peer->length-peer->sent,MSG_DONTWAIT);
                if(n>0){peer->sent+=(uint32_t)n;peer->last_progress=now;}
                else if(n==0 || (errno!=EAGAIN && errno!=EWOULDBLOCK && errno!=EINTR))drop=true;
            }
            if((uint32_t)(now-peer->last_progress)>4000U)drop=true;
            if(drop){close(peer->fd);peer->fd=-1;}
        }
        vTaskDelay(pdMS_TO_TICKS(50));
    }
}

void wd_probe_status_start(void)
{
    if(xTaskCreate(wd_status_server,"probe_status",4096,NULL,3,NULL)!=pdPASS)
        ESP_LOGE("wd_status","Status task allocation failed");
}
