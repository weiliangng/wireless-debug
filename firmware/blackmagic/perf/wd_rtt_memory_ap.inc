/* Memory-only SWD connection for SCV2 RTT. Included by adiv5_swd.c.
 * Never invokes DP/AP discovery, cortexm_prepare, attach, halt or resume.
 * SPDX-License-Identifier: GPL-3.0-or-later */
#include "adi.h"

adiv5_access_port_s *wd_rtt_memory_open(void)
{
    static adiv5_debug_port_s dp;
    static adiv5_access_port_s ap;
    memset(&dp, 0, sizeof(dp));
    memset(&ap, 0, sizeof(ap));
    dp.write_no_check = adiv5_swd_write_no_check;
    dp.read_no_check = adiv5_swd_read_no_check;
    dp.dp_read = adiv5_swd_read;
    dp.low_access = adiv5_swd_raw_access;
    dp.error = adiv5_swd_clear_error;
    dp.abort = adiv5_swd_abort;
    dp.ap_write = adiv5_ap_reg_write;
    dp.ap_read = adiv5_ap_reg_read;
    dp.mem_read = adiv5_mem_read_bytes;
    dp.mem_write = adiv5_mem_write_bytes;
    ap.dp = &dp;

    platform_max_frequency_set(4000000U);
    swdptap_init();
    platform_target_clk_output_enable(true);
    /* These reset only the wire protocol, never the target CPU. */
    dormant_to_swd_sequence();
    uint32_t id = adiv5_dp_read_dpidr(&dp);
    if (!id) {
        jtag_to_swd_sequence();
        dp.fault = 0;
        id = adiv5_dp_read_dpidr(&dp);
    }
    dp.version = (id & ADIV5_DP_DPIDR_VERSION_MASK) >> ADIV5_DP_DPIDR_VERSION_OFFSET;
    /* SCV2's G431 uses DPv1; do not guess multidrop selection or unlock parts. */
    if (!id || dp.version != 1U)
        return NULL;
    adiv5_dp_abort(&dp, ADIV5_DP_ABORT_STKERRCLR | ADIV5_DP_ABORT_WDERRCLR |
        ADIV5_DP_ABORT_ORUNERRCLR | ADIV5_DP_ABORT_STKCMPCLR);
    adiv5_dp_write(&dp, ADIV5_DP_SELECT, 0);
    /* Request existing debug/system power. Do not power-cycle or reset APs. */
    const uint32_t requests = ADIV5_DP_CTRLSTAT_CSYSPWRUPREQ | ADIV5_DP_CTRLSTAT_CDBGPWRUPREQ;
    const uint32_t acks = ADIV5_DP_CTRLSTAT_CSYSPWRUPACK | ADIV5_DP_CTRLSTAT_CDBGPWRUPACK;
    adiv5_dp_write(&dp, ADIV5_DP_CTRLSTAT, requests);
    platform_timeout_s timeout;
    platform_timeout_set(&timeout, 250U);
    while ((adiv5_dp_read(&dp, ADIV5_DP_CTRLSTAT) & acks) != acks) {
        if (platform_timeout_is_expired(&timeout))
            return NULL;
    }
    if (!adi_configure_ap(&ap) || ADIV5_AP_IDR_CLASS(ap.idr) != ADIV5_AP_IDR_CLASS_MEM ||
        ADIV5_AP_IDR_TYPE(ap.idr) != 1U || adiv5_dp_error(&dp))
        return NULL;
    return &ap;
}
