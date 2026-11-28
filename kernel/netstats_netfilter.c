// SPDX-License-Identifier: GPL-2.0
/**
 * netstats_netfilter.c - Netfilter IPv4 hooks for packet classification
 */

#include "netstats.h"

static unsigned int netstats_hook_rx(void *priv,
                                     struct sk_buff *skb,
                                     const struct nf_hook_state *state)
{
    const struct iphdr *iph;
    struct iphdr _iph;

    if (unlikely(!skb))
        return NF_ACCEPT;

    /* Validate that IPv4 header is accessible */
    iph = skb_header_pointer(skb, 0, sizeof(_iph), &_iph);
    if (!iph)
        iph = ip_hdr(skb);

    if (unlikely(!iph || iph->version != 4))
        return NF_ACCEPT;

    netstats_stats_record(NETSTATS_DIR_RX, iph->protocol, skb->len);
    return NF_ACCEPT;
}

static unsigned int netstats_hook_tx(void *priv,
                                     struct sk_buff *skb,
                                     const struct nf_hook_state *state)
{
    const struct iphdr *iph;
    struct iphdr _iph;

    if (unlikely(!skb))
        return NF_ACCEPT;

    /* Validate that IPv4 header is accessible */
    iph = skb_header_pointer(skb, 0, sizeof(_iph), &_iph);
    if (!iph)
        iph = ip_hdr(skb);

    if (unlikely(!iph || iph->version != 4))
        return NF_ACCEPT;

    netstats_stats_record(NETSTATS_DIR_TX, iph->protocol, skb->len);
    return NF_ACCEPT;
}

static struct nf_hook_ops netstats_nf_ops[2];

int netstats_netfilter_init(void)
{
    int ret;

    /* Hook 1: LOCAL_IN (Incoming IPv4 packets addressed to local sockets) */
    netstats_nf_ops[0].hook     = netstats_hook_rx;
    netstats_nf_ops[0].pf       = NFPROTO_IPV4;
    netstats_nf_ops[0].hooknum  = NF_INET_LOCAL_IN;
    netstats_nf_ops[0].priority = NF_IP_PRI_FIRST;

    /* Hook 2: LOCAL_OUT (Outgoing IPv4 packets generated locally) */
    netstats_nf_ops[1].hook     = netstats_hook_tx;
    netstats_nf_ops[1].pf       = NFPROTO_IPV4;
    netstats_nf_ops[1].hooknum  = NF_INET_LOCAL_OUT;
    netstats_nf_ops[1].priority = NF_IP_PRI_FIRST;

    ret = nf_register_net_hook(&init_net, &netstats_nf_ops[0]);
    if (ret) {
        pr_err("netstats: Failed to register LOCAL_IN netfilter hook: %d\n", ret);
        return ret;
    }

    ret = nf_register_net_hook(&init_net, &netstats_nf_ops[1]);
    if (ret) {
        pr_err("netstats: Failed to register LOCAL_OUT netfilter hook: %d\n", ret);
        nf_unregister_net_hook(&init_net, &netstats_nf_ops[0]);
        return ret;
    }

    pr_info("netstats: Netfilter IPv4 LOCAL_IN and LOCAL_OUT hooks registered\n");
    return 0;
}

void netstats_netfilter_exit(void)
{
    nf_unregister_net_hook(&init_net, &netstats_nf_ops[1]);
    nf_unregister_net_hook(&init_net, &netstats_nf_ops[0]);
    pr_info("netstats: Netfilter hooks unregistered\n");
}
