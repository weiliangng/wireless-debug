/* Pipelined ADIv5 SWD reads. SPDX-License-Identifier: GPL-3.0-or-later */
uint32_t wd_swd_stream_access(adiv5_debug_port_s *, uint8_t, uint16_t, uint32_t);
static bool wd_swd_read_block(adiv5_access_port_s *ap, void *dest,
    target_addr64_t src, size_t len)
{
    /* Leave byte/halfword, JTAG, ADIv6 and minimal-DP accesses upstream. */
    if (ap->dp->dp_read != adiv5_swd_read || ap->dp->low_access != adiv5_swd_raw_access || ap->dp->version > 2U ||
        (ap->dp->quirks & ADIV5_DP_QUIRK_MINDP) || (src & 3U) ||
        (len & 3U) || len < 8U || src > UINT32_MAX || len > UINT32_MAX - src)
        return false;
    adi_ap_mem_access_setup(ap, src, ALIGN_32BIT);
    if (ap->dp->fault)
        return true;
    uint8_t *out = dest;
    while (len) {
        /* MEM-AP TAR can wrap at each 1 KiB boundary. Flush before readdressing. */
        size_t block = 1024U - ((uint32_t)src & 1023U);
        if (block > len)
            block = len;
        if (out != (uint8_t *)dest)
            adiv5_dp_write(ap->dp, ADIV5_AP_TAR_LOW, (uint32_t)src);
        if (ap->dp->fault)
            return true;
        /* First AP read primes the pipeline. Its returned value is stale. */
        wd_swd_stream_access(ap->dp, ADIV5_LOW_READ, ADIV5_AP_DRW, 0);
        if (ap->dp->fault)
            return true;
        for (size_t i = 4U; i < block; i += 4U) {
            uint32_t word = wd_swd_stream_access(ap->dp, ADIV5_LOW_READ, ADIV5_AP_DRW, 0);
            if (ap->dp->fault)
                return true;
            memcpy(out, &word, 4U);
            out += 4U;
        }
        uint32_t word = adiv5_dp_low_access(ap->dp, ADIV5_LOW_READ, ADIV5_DP_RDBUFF, 0);
        if (ap->dp->fault)
            return true;
        memcpy(out, &word, 4U);
        out += 4U;
        src += block;
        len -= block;
    }
    return true;
}
