"""Generate explicit performance overlays without modifying pinned vendor files."""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / 'vendor' / 'esp32_blackmagic' / 'main'
PERF = ROOT / 'firmware' / 'blackmagic' / 'perf'


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Pinned source anchor changed: ' + old[:100])
    return text.replace(old, new, 1)


def generate(output):
    output.mkdir(parents=True, exist_ok=True)
    sources = {}
    for name in ('platform.c', 'swdptap.c', 'rtt.c', 'main.c', 'wifi.c', 'gdb_if.c', 'gdb_main.c', 'gdb_packet.c', 'target/adiv5.c', 'target/adiv5_swd.c', 'target/cortexm.c'):
        sources[name] = (VENDOR / name).read_text()
    # Match ESP-Serial-Bridge: stable per-board name from the AP MAC, fixed PSK.
    sources['wifi.c'] = replace_once(sources['wifi.c'],
        'static esp_netif_t *wifi_netif;',
        'static esp_netif_t *wifi_netif;\n#if CONFIG_BMP_WIFI_MODE_AP\n'
        '_Static_assert(sizeof(CONFIG_BMP_AP_SSID) <= 26, "AP prefix too long");\n'
        'static char wd_ap_ssid[33];\n#endif')
    sources['wifi.c'] = replace_once(sources['wifi.c'],
        '\t\t\t\t.ssid = CONFIG_BMP_AP_SSID,\n\t\t\t\t.ssid_len = strlen(CONFIG_BMP_AP_SSID),',
        '\t\t\t\t.ssid_len = 0,\n\t\t\t\t.pairwise_cipher = WIFI_CIPHER_TYPE_CCMP,')
    sources['wifi.c'] = replace_once(sources['wifi.c'],
        '\tif (strlen(CONFIG_BMP_AP_PASSWORD) == 0) {',
        '\tuint8_t wd_ap_mac[6];\n'
        '\tESP_ERROR_CHECK(esp_read_mac(wd_ap_mac, ESP_MAC_WIFI_SOFTAP));\n'
        '\tsnprintf(wd_ap_ssid, sizeof(wd_ap_ssid), "%s-%02X%02X%02X", CONFIG_BMP_AP_SSID,\n'
        '\t\twd_ap_mac[3], wd_ap_mac[4], wd_ap_mac[5]);\n'
        '\tmemcpy(config.ap.ssid, wd_ap_ssid, strlen(wd_ap_ssid));\n'
        '\tconfig.ap.ssid_len = strlen(wd_ap_ssid);\n'
        '\tif (strlen(CONFIG_BMP_AP_PASSWORD) == 0) {')
    sources['wifi.c'] = replace_once(sources['wifi.c'],
        'CONFIG_BMP_AP_SSID, CONFIG_BMP_AP_CHANNEL);',
        'wd_ap_ssid, CONFIG_BMP_AP_CHANNEL);')
    sources['wifi.c'] = replace_once(sources['wifi.c'],
        'IP 192.168.4.1\\n", CONFIG_BMP_AP_SSID,',
        'IP 192.168.4.1\\n", wd_ap_ssid,')
    sources['platform.c'] = replace_once(sources['platform.c'],
        'static uint32_t clock_half_cycles;', 'uint32_t clock_half_cycles;')
    sources['platform.c'] = replace_once(sources['platform.c'],
        'const command_s platform_cmd_list[] = {',
        '#include "wd_rtt_transport.h"\nconst command_s platform_cmd_list[] = {\n'
        '\t{"rtt_auto", wd_rtt_service_status, "Autonomous memory-only RTT status"},\n'
        '\t{"rtt_transport", wd_rtt_transport_status, "RTT staging and TCP counters"},\n'
        '\t{"rtt_cli", wd_cli_status, "Checked CLI channel and TCP counters"},')
    sources['swdptap.c'] = replace_once(sources['swdptap.c'],
        '#include "maths_utils.h"', '#include "maths_utils.h"\n#include "wd_fast_gpio.h"')
    sources['swdptap.c'] = replace_once(sources['swdptap.c'],
        'void swdptap_init(void)\n{', 'void swdptap_init(void)\n{\n\twd_swd_gpio_init();')
    # ESP32 holds timing in the GPIO wrapper. Divider zero must select the TAP's
    # existing fast loop instead of initializing volatile delay counters per bit.
    branch='if (target_clk_divider != UINT32_MAX)'
    if sources['swdptap.c'].count(branch)!=2:
        raise ValueError('Pinned SWD fast-path anchors changed')
    sources['swdptap.c']=sources['swdptap.c'].replace(branch,
        'if (target_clk_divider != 0U && target_clk_divider != UINT32_MAX)')
    sources['main.c'] = replace_once(sources['main.c'],
        'static void bmp_poll_loop(void)\n{', 'static void bmp_poll_loop(void)\n{\n\tuint32_t last_yield_ms=platform_time_ms(), last_halt_poll_ms=0;')
    sources['main.c'] = replace_once(sources['main.c'], '\t\tgdb_poll_target();',
        '\t\tuint32_t now_ms=platform_time_ms();\n'
        '\t\t/* Bound halt notifications to 10 ms while streaming RTT. */\n'
        '\t\tif (!rtt_enabled || (uint32_t)(now_ms-last_halt_poll_ms)>=10U) {\n'
        '\t\t\tgdb_poll_target();\n\t\t\tlast_halt_poll_ms=now_ms;\n\t\t}')
    sources['main.c'] = replace_once(sources['main.c'],
        '\t\t// Check again, as `gdb_poll_target()` may',
        '\t\twd_probe_refresh();\n\t\t// Check again, as `gdb_poll_target()` may')
    sources['main.c'] = replace_once(sources['main.c'], '\tgdb_main(packet);',
        '\twd_probe_debug_busy(true);\n\tgdb_main(packet);\n\twd_probe_debug_busy(false);')
    sources['main.c'] = replace_once(sources['main.c'], '\t\tvTaskDelay(1);',
        '\t\t/* Keep RTT collecting between periodic scheduler/watchdog yields. */\n'
        '\t\tif (!rtt_enabled || (uint32_t)(platform_time_ms()-last_yield_ms)>=10U) {\n'
        '\t\t\tvTaskDelay(1);\n\t\t\tlast_yield_ms=platform_time_ms();\n\t\t}')
    sources['main.c'] = replace_once(sources['main.c'],
        '\t\telse if (rtt_enabled)\n\t\t\tpoll_rtt(cur_target);',
        '\t\telse if (wd_rtt_memory_only_target(cur_target))\n\t\t\twd_rtt_service(true);\n'
        '\t\telse if (rtt_enabled)\n\t\t\tpoll_rtt(cur_target);')
    sources['gdb_if.c'] = replace_once(sources['gdb_if.c'], '#include "exception.h"',
        '#include "exception.h"\n#include "wd_rtt_transport.h"')
    sources['gdb_if.c'] = replace_once(sources['gdb_if.c'],
        '\twhile (gdb_if_conn < 0) {',
        '\twhile (gdb_if_conn < 0) {\n'
        '\t\tfd_set ready; FD_ZERO(&ready); FD_SET(gdb_if_serv, &ready);\n'
        '\t\tstruct timeval tick = {.tv_sec=0, .tv_usec=1000};\n'
        '\t\tif (select(gdb_if_serv+1, &ready, NULL, NULL, &tick) <= 0) {\n'
        '\t\t\twd_recovery_process();\n\t\t\twd_rtt_service(false);\n\t\t\tplatform_delay(1);\n\t\t\tcontinue;\n\t\t}')
    sources['gdb_if.c'] = replace_once(sources['gdb_if.c'],
        '\t\tgdb_if_conn = sock;', '\t\tgdb_if_conn = sock;\n\t\twd_probe_gdb_link(true);')
    sources['gdb_if.c'] = replace_once(sources['gdb_if.c'],
        '\tESP_LOGI(TAG, "GDB connection closed");',
        '\twd_rtt_gdb_changed();\n\twd_probe_gdb_link(false);\n\tESP_LOGI(TAG, "GDB connection closed");')
    sources['gdb_if.c'] += '''
/* Idle only: never poll SWD in a partial RSP packet or while waiting for ACK. */
char wd_gdb_getchar_idle(void)
{
    if (gdb_if_conn < 0) gdb_if_accept();
    for (;;) {
        fd_set ready; FD_ZERO(&ready); FD_SET(gdb_if_conn, &ready);
        struct timeval tick = {.tv_sec=0, .tv_usec=1000};
        if (select(gdb_if_conn+1, &ready, NULL, NULL, &tick) != 0)
            return gdb_if_getchar();
        wd_rtt_service(true);
        platform_delay(1);
    }
}
'''
    sources['gdb_main.c'] = replace_once(sources['gdb_main.c'], '#include "gdb_main.h"',
        '#include "gdb_main.h"\n#include "wd_probe_state.h"')
    sources['gdb_main.c'] = replace_once(sources['gdb_main.c'],
        '\ttarget_halt_reason_e reason = target_halt_poll(cur_target, &watch);',
        '\ttarget_halt_reason_e reason = target_halt_poll(cur_target, &watch);\n'
        '\twd_probe_cpu_observed(reason == TARGET_HALT_RUNNING ? WD_CPU_RUNNING :\n'
        '\t\treason == TARGET_HALT_ERROR ? WD_CPU_UNKNOWN : WD_CPU_HALTED);')
    sources['gdb_main.c'] = replace_once(sources['gdb_main.c'],
        '\t\tcur_target = target_attach_n(addr, &gdb_controller);',
        '\t\tcur_target = target_attach_n(addr, &gdb_controller);\n\t\twd_probe_refresh();')
    sources['target/cortexm.c'] = '#include "wd_probe_state.h"\n' + sources['target/cortexm.c']
    sources['target/cortexm.c'] = replace_once(sources['target/cortexm.c'],
        '\t\treason = target_halt_poll(target, NULL);',
        '\t\treason = target_halt_poll(target, NULL);\n'
        '\t/* Publish the existing attach observation, without an extra CPU read. */\n'
        '\twd_probe_cpu_observed_for(target, reason == TARGET_HALT_RUNNING ? WD_CPU_RUNNING :\n'
        '\t\treason == TARGET_HALT_ERROR ? WD_CPU_UNKNOWN : WD_CPU_HALTED);')
    resume_anchor = '\t\ttarget_halt_resume(cur_target, single_step);'
    if sources['gdb_main.c'].count(resume_anchor) != 2:
        raise ValueError('Pinned GDB resume anchors changed')
    sources['gdb_main.c'] = sources['gdb_main.c'].replace(resume_anchor,
        '\t\twd_probe_cpu_observed(WD_CPU_UNKNOWN);\n'+resume_anchor)
    sources['gdb_packet.c'] = replace_once(sources['gdb_packet.c'], '#include "gdb_if.h"',
        '#include "gdb_if.h"\n#include "wd_rtt_transport.h"')
    sources['gdb_packet.c'] = replace_once(sources['gdb_packet.c'],
        '\t\tconst char rx_char = gdb_if_getchar();\n\n\t\tswitch (state)',
        '\t\tconst char rx_char = state == PACKET_IDLE ? wd_gdb_getchar_idle() : gdb_if_getchar();\n\n\t\tswitch (state)')
    signature='uint32_t adiv5_swd_raw_access(adiv5_debug_port_s *dp, const uint8_t rnw, const uint16_t addr, const uint32_t value)'
    sources['target/adiv5_swd.c'] = replace_once(sources['target/adiv5_swd.c'],signature,
        'static uint32_t wd_swd_access(adiv5_debug_port_s *dp, const uint8_t rnw, const uint16_t addr, const uint32_t value, bool idle)')
    sources['target/adiv5_swd.c'] = replace_once(sources['target/adiv5_swd.c'],
        '\tswd_proc.seq_out(0, 8U);\n\n\treturn response;',
        '\t/* Back-to-back bulk AP reads need no trailing idle clocks.\n'
        '\t * The final RDBUFF access and all ordinary accesses retain eight. */\n'
        '\tif (idle) swd_proc.seq_out(0, 8U);\n\n\treturn response;')
    sources['target/adiv5_swd.c'] = replace_once(sources['target/adiv5_swd.c'],
        'void adiv5_swd_abort(', signature+'\n{ return wd_swd_access(dp,rnw,addr,value,true); }\n\n'
        'uint32_t wd_swd_stream_access(adiv5_debug_port_s *dp,uint8_t rnw,uint16_t addr,uint32_t value)\n'
        '{ return wd_swd_access(dp,rnw,addr,value,false); }\n\nvoid adiv5_swd_abort(')
    sources['target/adiv5_swd.c'] += '\n#include "wd_rtt_memory_ap.inc"\n'
    sources['target/adiv5_swd.c'] = replace_once(sources['target/adiv5_swd.c'],
        '#include "adiv5.h"', '#include "adiv5.h"\n#include "wd_rtt_transport.h"')
    sources['target/adiv5_swd.c'] = replace_once(sources['target/adiv5_swd.c'],
        'bool adiv5_swd_scan_targetid(const uint32_t targetid)\n{',
        'bool adiv5_swd_scan_targetid(const uint32_t targetid)\n{\n\twd_rtt_gdb_changed();')
    marker = 'void adiv5_mem_read_bytes(adiv5_access_port_s *const ap, void *dest, const target_addr64_t src, const size_t len)\n{'
    sources['target/adiv5.c'] = replace_once(sources['target/adiv5.c'], marker,
        '#include "wd_swd_block.inc"\n\n' + marker + '\n\tif (wd_swd_read_block(ap, dest, src, len))\n\t\treturn;')
    text = sources['rtt.c']
    start = text.index('static rtt_retval_e read_rtt(')
    end = text.index('\n/*********************************************************************', start)
    text = text[:start] + '#include "wd_rtt_down.inc"\n' + text[end:]
    start = text.index('static rtt_retval_e print_rtt(')
    end = text.index('\n/*********************************************************************', start)
    text = text[:start] + '#include "wd_rtt_read.inc"\n' + text[end:]
    sources['rtt.c'] = replace_once(text, '#include "rtt_if.h"',
        '#include "rtt_if.h"\n#include "wd_rtt_transport.h"')
    sources['rtt.c'] = replace_once(sources['rtt.c'],
        'target_mem32_read(cur_target, rtt_channel, rtt_cbaddr + 24U, rtt_cblock_size)',
        'wd_rtt_read_descriptors(cur_target, rtt_cblock_size)')
    for name, text in sources.items():
        dest = output / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists() or dest.read_text() != text:
            dest.write_text(text, newline='\n')
    return sources


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    generate(parser.parse_args().output)
