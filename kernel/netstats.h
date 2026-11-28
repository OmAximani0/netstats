/* SPDX-License-Identifier: GPL-2.0 */
/**
 * netstats.h - Internal definitions for NetStats kernel module
 */

#ifndef _NETSTATS_H
#define _NETSTATS_H

#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/init.h>
#include <linux/fs.h>
#include <linux/cdev.h>
#include <linux/device.h>
#include <linux/uaccess.h>
#include <linux/slab.h>
#include <linux/errno.h>
#include <linux/atomic.h>
#include <linux/ktime.h>
#include <linux/netfilter.h>
#include <linux/netfilter_ipv4.h>
#include <linux/ip.h>
#include <linux/skbuff.h>

#include "netstats_uapi.h"

#define NETSTATS_DEVICE_NAME "netstats"
#define NETSTATS_CLASS_NAME  "netstats"

enum netstats_direction {
    NETSTATS_DIR_RX,
    NETSTATS_DIR_TX,
};

/* Device management */
int netstats_device_init(void);
void netstats_device_exit(void);

/* Statistics management */
void netstats_stats_init(void);
void netstats_stats_reset(void);
void netstats_stats_record(enum netstats_direction dir, u8 protocol, u32 len);
void netstats_stats_get_cumulative(struct netstats_counters *out);

/* Netfilter hook management */
int netstats_netfilter_init(void);
void netstats_netfilter_exit(void);

#endif /* _NETSTATS_H */
