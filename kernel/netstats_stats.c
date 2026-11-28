// SPDX-License-Identifier: GPL-2.0
/**
 * netstats_stats.c - Concurrency-safe atomic traffic statistics
 */

#include "netstats.h"

struct netstats_atomic_counters {
    atomic64_t rx_packets;
    atomic64_t tx_packets;
    atomic64_t rx_bytes;
    atomic64_t tx_bytes;
    struct {
        atomic64_t packets;
        atomic64_t bytes;
    } tcp;
    struct {
        atomic64_t packets;
        atomic64_t bytes;
    } udp;
    struct {
        atomic64_t packets;
        atomic64_t bytes;
    } icmp;
    struct {
        atomic64_t packets;
        atomic64_t bytes;
    } other;
};

static struct netstats_atomic_counters netstats_counters;

void netstats_stats_init(void)
{
    netstats_stats_reset();
}

void netstats_stats_reset(void)
{
    atomic64_set(&netstats_counters.rx_packets, 0);
    atomic64_set(&netstats_counters.tx_packets, 0);
    atomic64_set(&netstats_counters.rx_bytes, 0);
    atomic64_set(&netstats_counters.tx_bytes, 0);

    atomic64_set(&netstats_counters.tcp.packets, 0);
    atomic64_set(&netstats_counters.tcp.bytes, 0);

    atomic64_set(&netstats_counters.udp.packets, 0);
    atomic64_set(&netstats_counters.udp.bytes, 0);

    atomic64_set(&netstats_counters.icmp.packets, 0);
    atomic64_set(&netstats_counters.icmp.bytes, 0);

    atomic64_set(&netstats_counters.other.packets, 0);
    atomic64_set(&netstats_counters.other.bytes, 0);
}

void netstats_stats_record(enum netstats_direction dir, u8 protocol, u32 len)
{
    /* Update directional counters */
    if (dir == NETSTATS_DIR_RX) {
        atomic64_inc(&netstats_counters.rx_packets);
        atomic64_add(len, &netstats_counters.rx_bytes);
    } else {
        atomic64_inc(&netstats_counters.tx_packets);
        atomic64_add(len, &netstats_counters.tx_bytes);
    }

    /* Update protocol-specific counters */
    switch (protocol) {
    case IPPROTO_TCP:
        atomic64_inc(&netstats_counters.tcp.packets);
        atomic64_add(len, &netstats_counters.tcp.bytes);
        break;
    case IPPROTO_UDP:
        atomic64_inc(&netstats_counters.udp.packets);
        atomic64_add(len, &netstats_counters.udp.bytes);
        break;
    case IPPROTO_ICMP:
        atomic64_inc(&netstats_counters.icmp.packets);
        atomic64_add(len, &netstats_counters.icmp.bytes);
        break;
    default:
        atomic64_inc(&netstats_counters.other.packets);
        atomic64_add(len, &netstats_counters.other.bytes);
        break;
    }
}

void netstats_stats_get_cumulative(struct netstats_counters *out)
{
    if (!out)
        return;

    out->rx_packets = atomic64_read(&netstats_counters.rx_packets);
    out->tx_packets = atomic64_read(&netstats_counters.tx_packets);
    out->rx_bytes   = atomic64_read(&netstats_counters.rx_bytes);
    out->tx_bytes   = atomic64_read(&netstats_counters.tx_bytes);

    out->tcp.packets = atomic64_read(&netstats_counters.tcp.packets);
    out->tcp.bytes   = atomic64_read(&netstats_counters.tcp.bytes);

    out->udp.packets = atomic64_read(&netstats_counters.udp.packets);
    out->udp.bytes   = atomic64_read(&netstats_counters.udp.bytes);

    out->icmp.packets = atomic64_read(&netstats_counters.icmp.packets);
    out->icmp.bytes   = atomic64_read(&netstats_counters.icmp.bytes);

    out->other.packets = atomic64_read(&netstats_counters.other.packets);
    out->other.bytes   = atomic64_read(&netstats_counters.other.bytes);
}
