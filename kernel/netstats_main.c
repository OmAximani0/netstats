// SPDX-License-Identifier: GPL-2.0
/**
 * netstats_main.c - Core entry and exit points for NetStats module
 */

#include "netstats.h"

static int __init netstats_init(void)
{
    int ret;

    pr_info("netstats: Initializing NetStats v%s (ABI v%u)\n",
            NETSTATS_DRIVER_VERSION, NETSTATS_ABI_VERSION);

    netstats_stats_init();

    ret = netstats_device_init();
    if (ret) {
        pr_err("netstats: Failed to initialize character device: %d\n", ret);
        return ret;
    }

    ret = netstats_netfilter_init();
    if (ret) {
        pr_err("netstats: Failed to initialize netfilter hooks: %d\n", ret);
        goto err_device_exit;
    }

    ret = netstats_timer_init();
    if (ret) {
        pr_err("netstats: Failed to initialize sampling timer: %d\n", ret);
        goto err_netfilter_exit;
    }

    pr_info("netstats: Module fully initialized (hooks and timer active)\n");
    return 0;

err_netfilter_exit:
    netstats_netfilter_exit();
err_device_exit:
    netstats_device_exit();
    return ret;
}

static void __exit netstats_exit(void)
{
    pr_info("netstats: Unloading NetStats module\n");
    netstats_timer_exit();
    netstats_netfilter_exit();
    netstats_device_exit();
    pr_info("netstats: Module unloaded cleanly\n");
}

module_init(netstats_init);
module_exit(netstats_exit);

MODULE_LICENSE("GPL");
MODULE_AUTHOR("NetStats Team");
MODULE_DESCRIPTION("Linux Kernel Network Traffic Statistics Monitor");
MODULE_VERSION(NETSTATS_DRIVER_VERSION);
