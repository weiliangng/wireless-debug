/* Dedicated checked CLI channel. SPDX-License-Identifier: GPL-3.0-or-later */
#include "general.h"
#include "wd_rtt_transport.h"
#include "rtt_cli_protocol.h"
#include "gdb_packet.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lwip/sockets.h"
#include <string.h>

#define CLI_TX_SIZE 8192u
static uint8_t tx[CLI_TX_SIZE], rx[RTT_CLI_MAX_REQUEST];
static uint32_t tx_head, tx_tail, rx_used, rx_at;
static uint32_t requests, invalid, down_errors, sent, no_client_bytes, blocked;
static bool cli_connected;
static portMUX_TYPE cli_lock=portMUX_INITIALIZER_UNLOCKED;

uint32_t wd_cli_blocked_count(void) {
    portENTER_CRITICAL(&cli_lock); uint32_t count=blocked; portEXIT_CRITICAL(&cli_lock);return count;
}

bool wd_cli_has_client(void) {
    portENTER_CRITICAL(&cli_lock);
    bool client=cli_connected;
    portEXIT_CRITICAL(&cli_lock);
    return client;
}

uint32_t wd_cli_available(void) {
    portENTER_CRITICAL(&cli_lock);
    uint32_t n=cli_connected ? CLI_TX_SIZE-(tx_head-tx_tail) : CLI_TX_SIZE;
    portEXIT_CRITICAL(&cli_lock); return n;
}
uint32_t wd_cli_write(const char *data,uint32_t n) {
    portENTER_CRITICAL(&cli_lock);
    if(!cli_connected) {no_client_bytes+=n;portEXIT_CRITICAL(&cli_lock);return n;}
    if(n>CLI_TX_SIZE-(tx_head-tx_tail)) {portEXIT_CRITICAL(&cli_lock);return 0;}
    uint32_t at=tx_head&(CLI_TX_SIZE-1u),first=CLI_TX_SIZE-at;
    if(first>n)first=n;
    memcpy(tx+at,data,first);memcpy(tx,data+first,n-first);tx_head+=n;
    portEXIT_CRITICAL(&cli_lock);return n;
}
uint32_t wd_cli_down_peek(const uint8_t **data) {
    portENTER_CRITICAL(&cli_lock);
    *data=rx+rx_at;uint32_t n=rx_used-rx_at;
    portEXIT_CRITICAL(&cli_lock);return n;
}
void wd_cli_down_consume(uint32_t n) {
    portENTER_CRITICAL(&cli_lock);
    rx_at+=n;
    if(rx_at==rx_used)rx_at=rx_used=0;
    portEXIT_CRITICAL(&cli_lock);
}
void wd_cli_down_abort(void) {
    /* A failed SWD commit has an uncertain result. Never replay its bytes. */
    portENTER_CRITICAL(&cli_lock);
    if(rx_at<rx_used)++down_errors;
    rx_at=rx_used=0;
    portEXIT_CRITICAL(&cli_lock);
}
bool wd_cli_status(target_s *target,int argc,const char **argv) {
    (void)target;(void)argc;(void)argv;
    portENTER_CRITICAL(&cli_lock);
    uint32_t a=requests,b=invalid,c=down_errors,d=rx_used-rx_at,e=tx_head-tx_tail,f=sent,g=no_client_bytes;
    bool connected=cli_connected;
    portEXIT_CRITICAL(&cli_lock);
    gdb_outf("RTT_CLI port=19022 connected=%u requests=%"PRIu32" invalid=%"PRIu32
        " down_errors=%"PRIu32" pending=%"PRIu32" tx_used=%"PRIu32
        " sent=%"PRIu32" no_client_bytes=%"PRIu32"\n",connected,a,b,c,d,e,f,g);
    return true;
}
static void cli_server(void *arg) {
    (void)arg;
    int listener=socket(AF_INET,SOCK_STREAM,IPPROTO_TCP),one=1;
    if(listener<0){vTaskDelete(NULL);return;}
    setsockopt(listener,SOL_SOCKET,SO_REUSEADDR,&one,sizeof one);
    struct sockaddr_in addr={.sin_family=AF_INET,.sin_port=htons(19022),.sin_addr.s_addr=htonl(INADDR_ANY)};
    if(bind(listener,(struct sockaddr*)&addr,sizeof addr)||listen(listener,1)){
        close(listener);vTaskDelete(NULL);return;
    }
    fcntl(listener,F_SETFL,O_NONBLOCK);
    int client=-1;bool submitted=false;rtt_cli_decoder decoder={0};TickType_t opened=0;
    for(;;){
        int incoming=accept(listener,NULL,NULL);
        if(incoming>=0){
            if(client>=0)close(incoming);
            else if(!wd_probe_cli_allowed()){
                close(incoming);portENTER_CRITICAL(&cli_lock);++blocked;portEXIT_CRITICAL(&cli_lock);
            }
            else{
                client=incoming;submitted=false;decoder.used=0;opened=xTaskGetTickCount();
                fcntl(client,F_SETFL,O_NONBLOCK);
                setsockopt(client,IPPROTO_TCP,TCP_NODELAY,&one,sizeof one);
                portENTER_CRITICAL(&cli_lock);
                cli_connected=true;tx_tail=0;
                static const char hello[]="SCV2-RTT-CLI/1\n";
                tx_head=sizeof hello-1;memcpy(tx,hello,tx_head);
                portEXIT_CRITICAL(&cli_lock);
            }
        }
        bool drop=false,progress=false;
        if(client>=0){
            if(!wd_probe_cli_allowed()){
                portENTER_CRITICAL(&cli_lock);++blocked;portEXIT_CRITICAL(&cli_lock);drop=true;
            }
            uint8_t bytes[128];int n=recv(client,bytes,sizeof bytes,MSG_DONTWAIT);
            if(n==0||(n<0&&errno!=EAGAIN&&errno!=EWOULDBLOCK&&errno!=EINTR))drop=true;
            if(n>0){
                for(int i=0;i<n&&!drop;i++){
                    if(submitted){drop=true;break;}
                    int frame=rtt_cli_feed(&decoder,bytes[i]);
                    if(frame<0){portENTER_CRITICAL(&cli_lock);++invalid;portEXIT_CRITICAL(&cli_lock);drop=true;}
                    if(frame==1){
                        portENTER_CRITICAL(&cli_lock);
                        if(rx_used || !wd_probe_cli_allowed())drop=true;
                        else {memcpy(rx,decoder.bytes,decoder.expected);rx_used=decoder.expected;rx_at=0;++requests;submitted=true;}
                        portEXIT_CRITICAL(&cli_lock);
                    }
                }
            }
            portENTER_CRITICAL(&cli_lock);
            uint32_t at=tx_tail&(CLI_TX_SIZE-1u),count=tx_head-tx_tail;
            if(count>CLI_TX_SIZE-at)count=CLI_TX_SIZE-at;
            portEXIT_CRITICAL(&cli_lock);
            if(count&&!drop){
                int n=send(client,tx+at,count,MSG_DONTWAIT);
                if(n>0){portENTER_CRITICAL(&cli_lock);tx_tail+=n;sent+=n;portEXIT_CRITICAL(&cli_lock);progress=true;}
                else if(n==0||(errno!=EAGAIN&&errno!=EWOULDBLOCK&&errno!=EINTR))drop=true;
            }
            if((TickType_t)(xTaskGetTickCount()-opened)>pdMS_TO_TICKS(submitted?15000:5000))drop=true;
            if(drop){
                close(client);client=-1;
                portENTER_CRITICAL(&cli_lock);cli_connected=false;tx_tail=tx_head;portEXIT_CRITICAL(&cli_lock);
            }
        }
        if(!progress)vTaskDelay(1);
    }
}
void wd_cli_start(void) { (void)xTaskCreate(cli_server,"rtt_cli",4096,NULL,3,NULL); }
