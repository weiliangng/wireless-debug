/* Bounded SPSC RTT buffer and nonblocking TCP sender.
 * SPDX-License-Identifier: GPL-3.0-or-later */
#include "general.h"
#include "rtt_if.h"
#include "wd_rtt_transport.h"
#include "wd_byte_ring.h"
#include "gdb_packet.h"
#include "esp_log.h"
#include "esp_system.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lwip/sockets.h"
#include <string.h>

static wd_byte_ring ring;
static uint32_t high_water, rejected, connections, stalls;
static uint64_t queued_bytes, sent_bytes;
static bool connected;
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;

uint32_t wd_rtt_available(void)
{
    portENTER_CRITICAL(&lock);
    uint32_t available = wd_ring_free(&ring);
    portEXIT_CRITICAL(&lock);
    return available;
}

uint32_t wd_rtt_dropped_chunks(void)
{
    portENTER_CRITICAL(&lock);
    uint32_t value = rejected;
    portEXIT_CRITICAL(&lock);
    return value;
}

/* Only the GDB/SWD task produces. The network task only advances tail.
 * Capacity checked before SWD extraction stays available until this write. */
uint32_t rtt_write(uint32_t channel, const char *data, uint32_t length)
{
    if (channel != 1 || !length)
        return length;
    portENTER_CRITICAL(&lock);
    bool accepted = wd_ring_write(&ring, data, length);
    if (!accepted) ++rejected;
    else {
        queued_bytes += length;
        if (wd_ring_used(&ring) > high_water) high_water = wd_ring_used(&ring);
    }
    portEXIT_CRITICAL(&lock);
    return accepted ? length : 0;
}

bool rtt_nodata(uint32_t channel) { (void)channel; return true; }
int32_t rtt_getchar(uint32_t channel) { (void)channel; return -1; }
void rtt_load_recv_buf(const char *data, size_t length) { (void)data; (void)length; }

bool wd_rtt_transport_status(target_s *target, int argc, const char **argv)
{
    (void)target; (void)argc; (void)argv;
    portENTER_CRITICAL(&lock);
    uint32_t used = wd_ring_used(&ring), high = high_water, rejects = rejected;
    uint32_t connects = connections, waits = stalls;
    uint64_t queued = queued_bytes, sent = sent_bytes;
    bool client = connected;
    portEXIT_CRITICAL(&lock);
    gdb_outf("RTT_TRANSPORT capacity=%u used=%" PRIu32 " high=%" PRIu32
        " rejected=%" PRIu32 " queued=%" PRIu64 " sent=%" PRIu64
        " connections=%" PRIu32 " stalls=%" PRIu32 " connected=%u"
        " free_heap=%" PRIu32 " min_heap=%" PRIu32 " cpu_mhz=%u tick_hz=%u\n",
        WD_RING_CAPACITY, used, high, rejects, queued, sent, connects, waits, client,
        esp_get_free_heap_size(), esp_get_minimum_free_heap_size(),
        CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ, CONFIG_FREERTOS_HZ);
    return true;
}

static void server(void *arg)
{
    (void)arg;
    int listener = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP), one = 1;
    if (listener < 0) { vTaskDelete(NULL); return; }
    setsockopt(listener, SOL_SOCKET, SO_REUSEADDR, &one, sizeof(one));
    struct sockaddr_in addr = {.sin_family=AF_INET, .sin_port=htons(19021),
        .sin_addr.s_addr=htonl(INADDR_ANY)};
    if (bind(listener, (struct sockaddr *)&addr, sizeof(addr)) || listen(listener, 1)) {
        close(listener); vTaskDelete(NULL); return;
    }
    fcntl(listener, F_SETFL, O_NONBLOCK);
    ESP_LOGI("wd_rtt", "Channel 1 TCP 19021, 64 KiB staging, backpressure enabled");
    int client = -1;
    for (;;) {
        int incoming = accept(listener, NULL, NULL);
        if (incoming >= 0) {
            if (client >= 0) close(incoming);
            else {
                client = incoming;
                fcntl(client, F_SETFL, O_NONBLOCK);
                setsockopt(client, IPPROTO_TCP, TCP_NODELAY, &one, sizeof(one));
                portENTER_CRITICAL(&lock); connected=true; ++connections; portEXIT_CRITICAL(&lock);
            }
        }
        if (client >= 0) {
            char discard[128];
            int n = recv(client, discard, sizeof(discard), MSG_DONTWAIT);
            if (!n || (n < 0 && errno != EAGAIN && errno != EWOULDBLOCK && errno != EINTR)) {
                close(client); client = -1;
                portENTER_CRITICAL(&lock); connected=false; portEXIT_CRITICAL(&lock);
            }
        }
        bool progress = false;
        if (client >= 0) {
            portENTER_CRITICAL(&lock);
            const uint8_t *data;
            uint32_t count = wd_ring_peek(&ring, &data);
            portEXIT_CRITICAL(&lock);
            if (count > 4096U) count = 4096U;
            if (count) {
                int n = send(client, data, count, MSG_DONTWAIT);
                if (n > 0) {
                    portENTER_CRITICAL(&lock);
                    wd_ring_consume(&ring, (uint32_t)n); sent_bytes += n;
                    portEXIT_CRITICAL(&lock);
                    progress = true;
                } else if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR)) {
                    portENTER_CRITICAL(&lock); ++stalls; portEXIT_CRITICAL(&lock);
                } else {
                    close(client); client = -1;
                    portENTER_CRITICAL(&lock); connected=false; portEXIT_CRITICAL(&lock);
                }
            }
        }
        /* Keep partial sends and EAGAIN data. Network stalls never discard it.
         * Yield when idle/full TCP, avoiding watchdog starvation. */
        if (!progress) vTaskDelay(1);
    }
}

void rtt_transport_start(void)
{
    if (xTaskCreate(server, "rtt_tcp", 4096, NULL, 3, NULL) != pdPASS)
        ESP_LOGE("wd_rtt", "RTT sender task allocation failed");
}
