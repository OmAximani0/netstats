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

#include "netstats_uapi.h"

#define NETSTATS_DEVICE_NAME "netstats"
#define NETSTATS_CLASS_NAME  "netstats"

/* Device management declarations */
int netstats_device_init(void);
void netstats_device_exit(void);

#endif /* _NETSTATS_H */
