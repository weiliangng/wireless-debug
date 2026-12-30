/* Capacity-aware RTT reader. SPDX-License-Identifier: GPL-3.0-or-later */
static rtt_retval_e print_rtt(target_s *const cur_target, const uint32_t i)
{
    if (!cur_target || !rtt_channel[i].buf_addr || !rtt_channel[i].buf_size)
        return RTT_IDLE;
    const uint32_t size = rtt_channel[i].buf_size;
    const uint32_t head = rtt_channel[i].head;
    uint32_t tail = rtt_channel[i].tail;
    if (head >= size || tail >= size)
        return RTT_ERR;
    uint32_t count = head >= tail ? head - tail : size - tail + head;
    if (!count)
        return RTT_IDLE;
    if (count > sizeof(xmit_buf) - 8U)
        count = sizeof(xmit_buf) - 8U;
    const uint32_t capacity = i == 0U ? wd_cli_available() : wd_rtt_available();
    if (count > capacity)
        count = capacity;
    if (!count)
        return RTT_IDLE;
    uint32_t first = size - tail;
    if (first > count)
        first = count;
    if (rtt_aligned_mem_read(cur_target, xmit_buf, rtt_channel[i].buf_addr + tail, first))
        return RTT_ERR;
    if (count > first && rtt_aligned_mem_read(cur_target, xmit_buf + first,
            rtt_channel[i].buf_addr, count - first))
        return RTT_ERR;
    tail = (tail + count) % size;
    /* Single producer: available capacity cannot shrink during SWD reads.
     * The sender only frees storage. No target bytes are consumed when full.
     * Commit locally after the target acknowledges its tail update. */
    const uint32_t tail_addr = rtt_cbaddr + 24U + i * 24U + 16U;
    if (target_mem32_write(cur_target, tail_addr, &tail, sizeof(tail)))
        return RTT_ERR;
    if (rtt_write(i, xmit_buf, count) != count)
        return RTT_ERR; /* invariant violation, explicitly counted by backend */
    rtt_channel[i].tail = tail;
    return RTT_OK;
}

static uint32_t wd_rtt_read_descriptors(target_s *target, uint32_t full_size)
{
    bool only_one = rtt_num_up_chan > 1U && rtt_channel_enabled[1];
    for (uint32_t i=0; i<rtt_num_up_chan+rtt_num_down_chan; ++i)
        if (i != 1U && rtt_channel_enabled[i]) only_one=false;
    if (only_one)
        /* Live address/size/head/tail, without unused up-channel name/flags. */
        return target_mem32_read(target, &rtt_channel[1].buf_addr, rtt_cbaddr+52U, 16U);
    return target_mem32_read(target, rtt_channel, rtt_cbaddr+24U, full_size);
}
