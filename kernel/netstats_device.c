// SPDX-License-Identifier: GPL-2.0
/**
 * netstats_device.c - Character device driver interface (/dev/netstats)
 */

#include "netstats.h"

struct netstats_file_ctx {
    u64 last_seq;
};

static char *netstats_devnode(const struct device *dev, umode_t *mode)
{
    if (mode)
        *mode = 0660;
    return NULL;
}

static dev_t dev_num;
static struct cdev netstats_cdev;
static struct class *netstats_class;
static struct device *netstats_device;

static int netstats_open(struct inode *inode, struct file *file)
{
    struct netstats_file_ctx *ctx;

    ctx = kzalloc(sizeof(*ctx), GFP_KERNEL);
    if (!ctx)
        return -ENOMEM;

    ctx->last_seq = 0;
    file->private_data = ctx;

    pr_debug("netstats: Device opened by pid %d (%s)\n",
             current->pid, current->comm);
    return 0;
}

static int netstats_release(struct inode *inode, struct file *file)
{
    if (file->private_data) {
        kfree(file->private_data);
        file->private_data = NULL;
    }

    pr_debug("netstats: Device closed by pid %d (%s)\n",
             current->pid, current->comm);
    return 0;
}

static ssize_t netstats_read(struct file *file, char __user *buf, size_t count, loff_t *ppos)
{
    struct netstats_snapshot snap;
    struct netstats_file_ctx *ctx = file->private_data;

    if (*ppos >= sizeof(snap))
        return 0;

    if (count == 0)
        return 0;

    netstats_timer_get_latest_snapshot(&snap);
    if (ctx)
        ctx->last_seq = snap.sample_seq;

    if (count > sizeof(snap) - *ppos)
        count = sizeof(snap) - *ppos;

    if (copy_to_user(buf, ((char *)&snap) + *ppos, count))
        return -EFAULT;

    *ppos += count;
    return count;
}

static __poll_t netstats_poll(struct file *file, struct poll_table_struct *wait)
{
    struct netstats_file_ctx *ctx = file->private_data;
    __poll_t mask = 0;

    poll_wait(file, netstats_timer_get_waitq(), wait);

    if (ctx && netstats_timer_get_seq() > ctx->last_seq)
        mask |= EPOLLIN | EPOLLRDNORM;

    return mask;
}

static long netstats_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
    void __user *argp = (void __user *)arg;
    struct netstats_file_ctx *ctx = file->private_data;

    if (_IOC_TYPE(cmd) != NETSTATS_IOC_MAGIC) {
        pr_debug("netstats: Invalid IOCTL magic: 0x%x\n", _IOC_TYPE(cmd));
        return -ENOTTY;
    }

    switch (cmd) {
    case NETSTATS_IOC_GET_INFO: {
        struct netstats_info info;

        memset(&info, 0, sizeof(info));
        info.abi_version = NETSTATS_ABI_VERSION;
        info.min_interval_ms = NETSTATS_MIN_INTERVAL_MS;
        info.max_interval_ms = NETSTATS_MAX_INTERVAL_MS;
        info.cur_interval_ms = netstats_timer_get_interval();
        strscpy(info.driver_version, NETSTATS_DRIVER_VERSION, sizeof(info.driver_version));

        if (copy_to_user(argp, &info, sizeof(info)))
            return -EFAULT;

        return 0;
    }

    case NETSTATS_IOC_GET_STATS: {
        struct netstats_snapshot snap;

        memset(&snap, 0, sizeof(snap));
        netstats_timer_get_latest_snapshot(&snap);
        if (ctx)
            ctx->last_seq = snap.sample_seq;

        if (copy_to_user(argp, &snap, sizeof(snap)))
            return -EFAULT;

        return 0;
    }

    case NETSTATS_IOC_RESET_STATS: {
        netstats_stats_reset();
        netstats_timer_on_reset();
        pr_info("netstats: Statistics reset by user request\n");
        return 0;
    }

    case NETSTATS_IOC_SET_INTERVAL: {
        __u32 interval_ms;

        if (copy_from_user(&interval_ms, argp, sizeof(interval_ms)))
            return -EFAULT;

        return netstats_timer_set_interval(interval_ms);
    }

    default:
        pr_debug("netstats: Unrecognized IOCTL cmd: 0x%x\n", cmd);
        return -ENOTTY;
    }
}

static const struct file_operations netstats_fops = {
    .owner          = THIS_MODULE,
    .open           = netstats_open,
    .release        = netstats_release,
    .read           = netstats_read,
    .poll           = netstats_poll,
    .unlocked_ioctl = netstats_ioctl,
#ifdef CONFIG_COMPAT
    .compat_ioctl   = netstats_ioctl,
#endif
};

int netstats_device_init(void)
{
    int ret;

    /* 1. Allocate dynamic major and minor numbers */
    ret = alloc_chrdev_region(&dev_num, 0, 1, NETSTATS_DEVICE_NAME);
    if (ret < 0) {
        pr_err("netstats: alloc_chrdev_region failed: %d\n", ret);
        return ret;
    }

    /* 2. Initialize and register cdev */
    cdev_init(&netstats_cdev, &netstats_fops);
    netstats_cdev.owner = THIS_MODULE;

    ret = cdev_add(&netstats_cdev, dev_num, 1);
    if (ret < 0) {
        pr_err("netstats: cdev_add failed: %d\n", ret);
        goto err_unregister_chrdev;
    }

    /* 3. Create device class (Linux 6.4+ single argument class_create) */
    netstats_class = class_create(NETSTATS_CLASS_NAME);
    if (IS_ERR(netstats_class)) {
        ret = PTR_ERR(netstats_class);
        pr_err("netstats: class_create failed: %d\n", ret);
        goto err_cdev_del;
    }
    netstats_class->devnode = netstats_devnode;

    /* 4. Create device node /dev/netstats */
    netstats_device = device_create(netstats_class, NULL, dev_num, NULL, NETSTATS_DEVICE_NAME);
    if (IS_ERR(netstats_device)) {
        ret = PTR_ERR(netstats_device);
        pr_err("netstats: device_create failed: %d\n", ret);
        goto err_class_destroy;
    }

    pr_info("netstats: Character device created at /dev/%s (Major: %d, Minor: %d)\n",
            NETSTATS_DEVICE_NAME, MAJOR(dev_num), MINOR(dev_num));
    return 0;

err_class_destroy:
    class_destroy(netstats_class);
err_cdev_del:
    cdev_del(&netstats_cdev);
err_unregister_chrdev:
    unregister_chrdev_region(dev_num, 1);
    return ret;
}

void netstats_device_exit(void)
{
    if (netstats_device && !IS_ERR(netstats_device))
        device_destroy(netstats_class, dev_num);

    if (netstats_class && !IS_ERR(netstats_class))
        class_destroy(netstats_class);

    cdev_del(&netstats_cdev);
    unregister_chrdev_region(dev_num, 1);

    pr_info("netstats: Character device /dev/%s destroyed\n", NETSTATS_DEVICE_NAME);
}
