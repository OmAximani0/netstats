// SPDX-License-Identifier: GPL-2.0
/**
 * netstats_timer.c - Periodic kernel sampling timer and rate calculation
 */

#include <linux/timer.h>
#include <linux/spinlock.h>
#include <linux/wait.h>
#include <linux/jiffies.h>

#include "netstats.h"

struct netstats_sampler {
    struct timer_list timer;
    spinlock_t lock;
    wait_queue_head_t waitq;
    u32 interval_ms;
    u64 sample_seq;
    bool active;
    struct netstats_counters prev_counters;
    struct netstats_snapshot latest_snapshot;
};

static struct netstats_sampler sampler;

static void netstats_timer_callback(struct timer_list *t)
{
    struct netstats_counters current_counters;
    u64 rx_pkts_delta, tx_pkts_delta;
    u64 rx_bytes_delta, tx_bytes_delta;
    unsigned long flags;
    u32 interval;

    if (!sampler.active)
        return;

    netstats_stats_get_cumulative(&current_counters);

    spin_lock_irqsave(&sampler.lock, flags);

    interval = sampler.interval_ms ? sampler.interval_ms : NETSTATS_DEFAULT_INTERVAL_MS;

    rx_pkts_delta = (current_counters.rx_packets >= sampler.prev_counters.rx_packets) ?
                    (current_counters.rx_packets - sampler.prev_counters.rx_packets) : 0;
    tx_pkts_delta = (current_counters.tx_packets >= sampler.prev_counters.tx_packets) ?
                    (current_counters.tx_packets - sampler.prev_counters.tx_packets) : 0;

    rx_bytes_delta = (current_counters.rx_bytes >= sampler.prev_counters.rx_bytes) ?
                     (current_counters.rx_bytes - sampler.prev_counters.rx_bytes) : 0;
    tx_bytes_delta = (current_counters.tx_bytes >= sampler.prev_counters.tx_bytes) ?
                     (current_counters.tx_bytes - sampler.prev_counters.tx_bytes) : 0;

    sampler.prev_counters = current_counters;

    sampler.sample_seq++;
    sampler.latest_snapshot.version = NETSTATS_ABI_VERSION;
    sampler.latest_snapshot.interval_ms = interval;
    sampler.latest_snapshot.timestamp_ns = ktime_get_real_ns();
    sampler.latest_snapshot.sample_seq = sampler.sample_seq;
    sampler.latest_snapshot.cumulative = current_counters;

    sampler.latest_snapshot.rates.rx_pps = (rx_pkts_delta * 1000) / interval;
    sampler.latest_snapshot.rates.tx_pps = (tx_pkts_delta * 1000) / interval;
    sampler.latest_snapshot.rates.rx_bps = (rx_bytes_delta * 1000) / interval;
    sampler.latest_snapshot.rates.tx_bps = (tx_bytes_delta * 1000) / interval;

    spin_unlock_irqrestore(&sampler.lock, flags);

    /* Wake up waiting readers (poll/select/epoll) */
    wake_up_interruptible(&sampler.waitq);

    if (sampler.active)
        mod_timer(&sampler.timer, jiffies + msecs_to_jiffies(interval));
}

int netstats_timer_init(void)
{
    unsigned long flags;

    memset(&sampler, 0, sizeof(sampler));
    spin_lock_init(&sampler.lock);
    init_waitqueue_head(&sampler.waitq);

    sampler.interval_ms = NETSTATS_DEFAULT_INTERVAL_MS;
    sampler.active = true;

    spin_lock_irqsave(&sampler.lock, flags);
    sampler.latest_snapshot.version = NETSTATS_ABI_VERSION;
    sampler.latest_snapshot.interval_ms = sampler.interval_ms;
    sampler.latest_snapshot.timestamp_ns = ktime_get_real_ns();
    netstats_stats_get_cumulative(&sampler.latest_snapshot.cumulative);
    sampler.prev_counters = sampler.latest_snapshot.cumulative;
    spin_unlock_irqrestore(&sampler.lock, flags);

    timer_setup(&sampler.timer, netstats_timer_callback, 0);
    mod_timer(&sampler.timer, jiffies + msecs_to_jiffies(sampler.interval_ms));

    pr_info("netstats: Sampling timer initialized (interval: %u ms)\n",
            sampler.interval_ms);
    return 0;
}

void netstats_timer_exit(void)
{
    sampler.active = false;
    del_timer_sync(&sampler.timer);
    pr_info("netstats: Sampling timer stopped\n");
}

int netstats_timer_set_interval(u32 ms)
{
    unsigned long flags;

    if (ms < NETSTATS_MIN_INTERVAL_MS || ms > NETSTATS_MAX_INTERVAL_MS)
        return -EINVAL;

    spin_lock_irqsave(&sampler.lock, flags);
    sampler.interval_ms = ms;
    sampler.latest_snapshot.interval_ms = ms;
    if (sampler.active)
        mod_timer(&sampler.timer, jiffies + msecs_to_jiffies(ms));
    spin_unlock_irqrestore(&sampler.lock, flags);

    pr_info("netstats: Sampling interval set to %u ms\n", ms);
    return 0;
}

u32 netstats_timer_get_interval(void)
{
    unsigned long flags;
    u32 interval;

    spin_lock_irqsave(&sampler.lock, flags);
    interval = sampler.interval_ms;
    spin_unlock_irqrestore(&sampler.lock, flags);

    return interval;
}

void netstats_timer_get_latest_snapshot(struct netstats_snapshot *snap)
{
    unsigned long flags;

    if (!snap)
        return;

    spin_lock_irqsave(&sampler.lock, flags);
    /* Always populate latest live cumulative counters */
    netstats_stats_get_cumulative(&sampler.latest_snapshot.cumulative);
    *snap = sampler.latest_snapshot;
    spin_unlock_irqrestore(&sampler.lock, flags);
}

void netstats_timer_on_reset(void)
{
    unsigned long flags;

    spin_lock_irqsave(&sampler.lock, flags);
    memset(&sampler.prev_counters, 0, sizeof(sampler.prev_counters));
    memset(&sampler.latest_snapshot.cumulative, 0, sizeof(sampler.latest_snapshot.cumulative));
    memset(&sampler.latest_snapshot.rates, 0, sizeof(sampler.latest_snapshot.rates));
    spin_unlock_irqrestore(&sampler.lock, flags);
}

wait_queue_head_t *netstats_timer_get_waitq(void)
{
    return &sampler.waitq;
}

u64 netstats_timer_get_seq(void)
{
    unsigned long flags;
    u64 seq;

    spin_lock_irqsave(&sampler.lock, flags);
    seq = sampler.sample_seq;
    spin_unlock_irqrestore(&sampler.lock, flags);

    return seq;
}
