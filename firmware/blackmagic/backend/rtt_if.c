/* Wireless Debug RTT TCP backend. SPDX-License-Identifier: GPL-3.0-or-later */
#include "general.h"
#include "rtt_if.h"
#include "wd_rtt_transport.h"
#include <string.h>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "lwip/sockets.h"

typedef struct { unsigned length; char data[RTT_UP_BUF_SIZE]; } chunk_s;
static QueueHandle_t chunks;
static uint32_t dropped;
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;
static void drop(void) { portENTER_CRITICAL(&lock); ++dropped; portEXIT_CRITICAL(&lock); }
uint32_t wd_rtt_dropped_chunks(void) {
    portENTER_CRITICAL(&lock); uint32_t value=dropped; portEXIT_CRITICAL(&lock); return value;
}
uint32_t rtt_write(uint32_t channel, const char *data, uint32_t length) {
    // Channel 0 console must never mix with SCV2 telemetry on channel 1.
    if (channel != 1 || !length) return length;
    if (!chunks || length > RTT_UP_BUF_SIZE) { drop(); return 0; }
    chunk_s chunk = {.length=length};
    memcpy(chunk.data,data,length);
    if (xQueueSend(chunks,&chunk,0) != pdTRUE) {drop();return 0;}
    return length;
}
// Receive-only endpoint. Never forward network or monitor text into target RAM.
bool rtt_nodata(uint32_t channel) { (void)channel; return true; }
int32_t rtt_getchar(uint32_t channel) { (void)channel; return -1; }
void rtt_load_recv_buf(const char *data, size_t length) { (void)data; (void)length; }

static void server(void *arg) {
    (void)arg;
    int listener=socket(AF_INET,SOCK_STREAM,IPPROTO_TCP);
    if (listener<0) { ESP_LOGE("wd_rtt","socket failed"); vTaskDelete(NULL); return; }
    int one=1;
    setsockopt(listener,SOL_SOCKET,SO_REUSEADDR,&one,sizeof(one));
    struct sockaddr_in addr={.sin_family=AF_INET,.sin_port=htons(19021),.sin_addr.s_addr=htonl(INADDR_ANY)};
    if (bind(listener,(struct sockaddr*)&addr,sizeof(addr)) || listen(listener,1)) {
        ESP_LOGE("wd_rtt","bind/listen failed"); close(listener); vTaskDelete(NULL); return;
    }
    fcntl(listener,F_SETFL,O_NONBLOCK);
    ESP_LOGI("wd_rtt","Real Black Magic RTT channel 1 on TCP 19021, receive-only");
    int client=-1; chunk_s chunk;
    for (;;) {
        int incoming=accept(listener,NULL,NULL);
        if (incoming>=0) {
            if (client>=0) close(incoming);
            else { client=incoming; fcntl(client,F_SETFL,O_NONBLOCK);
                setsockopt(client,IPPROTO_TCP,TCP_NODELAY,&one,sizeof(one)); }
        }
        if (client>=0) {
            char discard[128]; int n=recv(client,discard,sizeof(discard),MSG_DONTWAIT);
            if (n==0 || (n<0 && errno!=EAGAIN && errno!=EWOULDBLOCK)) {close(client);client=-1;}
        }
        // Always yield at least one tick, including the 100 Hz IDF default.
        TickType_t wait=pdMS_TO_TICKS(5);
        if (xQueueReceive(chunks,&chunk,wait>0 ? wait : 1)==pdTRUE) {
            if (client<0) {drop();continue;}
            unsigned offset=0; TickType_t deadline=xTaskGetTickCount()+pdMS_TO_TICKS(100);
            while (offset<chunk.length) {
                int n=send(client,chunk.data+offset,chunk.length-offset,MSG_DONTWAIT);
                if (n>0) offset+=(unsigned)n;
                else if (n<0 && (errno==EWOULDBLOCK || errno==EAGAIN) &&
                         (int32_t)(deadline-xTaskGetTickCount())>0) vTaskDelay(1);
                else {drop();close(client);client=-1;break;}
            }
        }
    }
}
void rtt_transport_start(void) {
    chunks=xQueueCreate(8,sizeof(chunk_s));
    if (chunks) xTaskCreate(server,"rtt_tcp",4096,NULL,3,NULL);
}
