/* SPDX-License-Identifier: GPL-2.0 WITH Linux-syscall-note */
/**
 * netstats_uapi.h - User-space API for NetStats kernel monitor
 */

#ifndef _UAPI_NETSTATS_H
#define _UAPI_NETSTATS_H

#ifdef __KERNEL__
#include <linux/types.h>
#include <linux/ioctl.h>
#else
#include <stdint.h>
#include <linux/types.h>
#include <sys/ioctl.h>
#endif

#define NETSTATS_ABI_VERSION        1
#define NETSTATS_DRIVER_VERSION    "1.0.0"

#define NETSTATS_MIN_INTERVAL_MS    250
#define NETSTATS_MAX_INTERVAL_MS    5000
#define NETSTATS_DEFAULT_INTERVAL_MS 1000

/* Protocol-specific statistics */
struct netstats_proto_counters {
    __u64 packets;
    __u64 bytes;
};

/* Cumulative traffic counters */
struct netstats_counters {
    __u64 rx_packets;
    __u64 tx_packets;
    __u64 rx_bytes;
    __u64 tx_bytes;
    struct netstats_proto_counters tcp;
    struct netstats_proto_counters udp;
    struct netstats_proto_counters icmp;
    struct netstats_proto_counters other;
};

/* Instantaneous rates calculated over sampling interval */
struct netstats_rates {
    __u64 rx_pps;
    __u64 tx_pps;
    __u64 rx_bps;
    __u64 tx_bps;
};

/* Complete statistics snapshot */
struct netstats_snapshot {
    __u32 version;                        /* NETSTATS_ABI_VERSION */
    __u32 interval_ms;                    /* Active sampling interval in ms */
    __u64 timestamp_ns;                   /* Monotonic snapshot timestamp in nanoseconds */
    __u64 sample_seq;                     /* Sequence counter, increments on every sample */
    struct netstats_counters cumulative;  /* Cumulative totals */
    struct netstats_rates rates;          /* Computed rates */
};

/* Device & driver information */
struct netstats_info {
    __u32 abi_version;
    __u32 min_interval_ms;
    __u32 max_interval_ms;
    __u32 cur_interval_ms;
    char driver_version[16];
};

/* IOCTL Command Definitions */
#define NETSTATS_IOC_MAGIC 'N'

#define NETSTATS_IOC_GET_STATS    _IOR(NETSTATS_IOC_MAGIC, 1, struct netstats_snapshot)
#define NETSTATS_IOC_RESET_STATS  _IO(NETSTATS_IOC_MAGIC, 2)
#define NETSTATS_IOC_SET_INTERVAL _IOW(NETSTATS_IOC_MAGIC, 3, __u32)
#define NETSTATS_IOC_GET_INFO     _IOR(NETSTATS_IOC_MAGIC, 4, struct netstats_info)

#endif /* _UAPI_NETSTATS_H */
