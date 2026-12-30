/* Bounded SPSC RTT buffer and nonblocking TCP sender.
 * SPDX-License-Identifier: GPL-3.0-or-later */
#include "general.h"
#include "platform.h"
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
#include <stdio.h>

static wd_byte_ring ring;
static uint32_t high_water, rejected, connections, stalls, stalled_disconnects;
static uint64_t queued_bytes, sent_bytes;
static bool connected;
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;

bool wd_rtt_has_client(void)
{
    portENTER_CRITICAL(&lock);
    bool client = connected;
    portEXIT_CRITICAL(&lock);
    return client || wd_cli_has_client();
}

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
    if (channel == 0) return wd_cli_write(data,length);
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
    uint32_t connects = connections, waits = stalls, stale = stalled_disconnects;
    uint64_t queued = queued_bytes, sent = sent_bytes;
    bool client = connected;
    portEXIT_CRITICAL(&lock);
    gdb_outf("RTT_TRANSPORT capacity=%u used=%" PRIu32 " high=%" PRIu32
        " rejected=%" PRIu32 " queued=%" PRIu64 " sent=%" PRIu64
        " connections=%" PRIu32 " stalls=%" PRIu32 " connected=%u"
        " stalled_disconnects=%" PRIu32
        " free_heap=%" PRIu32 " min_heap=%" PRIu32 " cpu_mhz=%u tick_hz=%u\n",
        WD_RING_CAPACITY, used, high, rejects, queued, sent, connects, waits, client, stale,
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
    TickType_t last_progress = xTaskGetTickCount();
    for (;;) {
        int incoming = accept(listener, NULL, NULL);
        if (incoming >= 0) {
            if (client >= 0) close(incoming);
            else {
                client = incoming;
                fcntl(client, F_SETFL, O_NONBLOCK);
                setsockopt(client, IPPROTO_TCP, TCP_NODELAY, &one, sizeof(one));
                setsockopt(client, SOL_SOCKET, SO_KEEPALIVE, &one, sizeof(one));
                const int idle = 5, interval = 1, probes = 3;
                setsockopt(client, IPPROTO_TCP, TCP_KEEPIDLE, &idle, sizeof(idle));
                setsockopt(client, IPPROTO_TCP, TCP_KEEPINTVL, &interval, sizeof(interval));
                setsockopt(client, IPPROTO_TCP, TCP_KEEPCNT, &probes, sizeof(probes));
                last_progress = xTaskGetTickCount();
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
        if (client >= 0 && !wd_probe_stream_allowed()) {
            /* Debugger halt/setup is intentional, never a stalled viewer. */
            last_progress = xTaskGetTickCount();
        } else if (client >= 0) {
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
                    last_progress = xTaskGetTickCount();
                } else if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR)) {
                    portENTER_CRITICAL(&lock); ++stalls; portEXIT_CRITICAL(&lock);
                } else {
                    close(client); client = -1;
                    portENTER_CRITICAL(&lock); connected=false; portEXIT_CRITICAL(&lock);
                }
                /* A lost peer must not reserve the single viewer forever.
                 * Preserve queued bytes, but release a non-reading/stale TCP
                 * connection after 5 seconds without send progress. */
                if (client >= 0 && !progress &&
                    (TickType_t)(xTaskGetTickCount() - last_progress) >= pdMS_TO_TICKS(5000)) {
                    close(client); client = -1;
                    portENTER_CRITICAL(&lock);
                    connected = false; ++stalled_disconnects;
                    portEXIT_CRITICAL(&lock);
                }
            } else {
                /* No queued telemetry is normal at a debugger stop. */
                last_progress = xTaskGetTickCount();
            }
        }
        /* Keep partial sends and EAGAIN data. Network stalls never discard it.
         * Yield when idle/full TCP, avoiding watchdog starvation. */
        if (!progress) vTaskDelay(1);
    }
}

#include "wd_probe_status_server.inc"

void rtt_transport_start(void)
{
    wd_cli_start();
    wd_probe_status_start();
    if (xTaskCreate(server, "rtt_tcp", 4096, NULL, 3, NULL) != pdPASS)
        ESP_LOGE("wd_rtt", "RTT sender task allocation failed");
}
