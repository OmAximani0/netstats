/**
 * netstats_cli.c - Userspace debugging and test utility for /dev/netstats
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <poll.h>
#include <inttypes.h>

#include "netstats_uapi.h"

#define DEVICE_PATH "/dev/netstats"

static void print_usage(const char *prog)
{
    fprintf(stderr, "Usage: %s [OPTIONS]\n", prog);
    fprintf(stderr, "Options:\n");
    fprintf(stderr, "  --info              Display driver and ABI information\n");
    fprintf(stderr, "  --stats             Display latest statistics snapshot\n");
    fprintf(stderr, "  --json              Display latest statistics in JSON format\n");
    fprintf(stderr, "  --summary           Display concise single-line summary\n");
    fprintf(stderr, "  --reset             Reset cumulative kernel statistics\n");
    fprintf(stderr, "  --interval <ms>     Set sampling interval (250 - 5000 ms)\n");
    fprintf(stderr, "  --watch [count]     Continuously monitor statistics (default: infinite)\n");
    fprintf(stderr, "  --help              Display this help message\n");
}

static int open_device(int flags)
{
    int fd = open(DEVICE_PATH, flags);
    if (fd < 0) {
        fprintf(stderr, "Error opening %s: %s\n", DEVICE_PATH, strerror(errno));
        if (errno == ENOENT) {
            fprintf(stderr, "Ensure netstats kernel module is loaded: ./scripts/load.sh\n");
        } else if (errno == EACCES) {
            fprintf(stderr, "Permission denied. Ensure current user is in 'netstats' group.\n");
        }
    }
    return fd;
}

static int cmd_info(int fd)
{
    struct netstats_info info;
    memset(&info, 0, sizeof(info));

    if (ioctl(fd, NETSTATS_IOC_GET_INFO, &info) < 0) {
        perror("ioctl(NETSTATS_IOC_GET_INFO)");
        return 1;
    }

    printf("=== NetStats Driver Information ===\n");
    printf("Driver Version:   %s\n", info.driver_version);
    printf("ABI Version:      %u\n", (unsigned int)info.abi_version);
    printf("Current Interval: %u ms\n", (unsigned int)info.cur_interval_ms);
    printf("Allowed Interval: %u ms - %u ms\n",
           (unsigned int)info.min_interval_ms, (unsigned int)info.max_interval_ms);
    return 0;
}

static int cmd_stats(int fd, int json_format)
{
    struct netstats_snapshot snap;
    memset(&snap, 0, sizeof(snap));

    if (ioctl(fd, NETSTATS_IOC_GET_STATS, &snap) < 0) {
        perror("ioctl(NETSTATS_IOC_GET_STATS)");
        return 1;
    }

    if (json_format) {
        printf("{\n");
        printf("  \"abi_version\": %u,\n", (unsigned int)snap.version);
        printf("  \"interval_ms\": %u,\n", (unsigned int)snap.interval_ms);
        printf("  \"timestamp_ns\": %llu,\n", (unsigned long long)snap.timestamp_ns);
        printf("  \"sample_seq\": %llu,\n", (unsigned long long)snap.sample_seq);
        printf("  \"cumulative\": {\n");
        printf("    \"rx_packets\": %llu, \"tx_packets\": %llu,\n",
               (unsigned long long)snap.cumulative.rx_packets,
               (unsigned long long)snap.cumulative.tx_packets);
        printf("    \"rx_bytes\": %llu, \"tx_bytes\": %llu,\n",
               (unsigned long long)snap.cumulative.rx_bytes,
               (unsigned long long)snap.cumulative.tx_bytes);
        printf("    \"tcp\": {\"packets\": %llu, \"bytes\": %llu},\n",
               (unsigned long long)snap.cumulative.tcp.packets,
               (unsigned long long)snap.cumulative.tcp.bytes);
        printf("    \"udp\": {\"packets\": %llu, \"bytes\": %llu},\n",
               (unsigned long long)snap.cumulative.udp.packets,
               (unsigned long long)snap.cumulative.udp.bytes);
        printf("    \"icmp\": {\"packets\": %llu, \"bytes\": %llu},\n",
               (unsigned long long)snap.cumulative.icmp.packets,
               (unsigned long long)snap.cumulative.icmp.bytes);
        printf("    \"other\": {\"packets\": %llu, \"bytes\": %llu}\n",
               (unsigned long long)snap.cumulative.other.packets,
               (unsigned long long)snap.cumulative.other.bytes);
        printf("  },\n");
        printf("  \"rates\": {\n");
        printf("    \"rx_pps\": %llu, \"tx_pps\": %llu,\n",
               (unsigned long long)snap.rates.rx_pps,
               (unsigned long long)snap.rates.tx_pps);
        printf("    \"rx_bps\": %llu, \"tx_bps\": %llu\n",
               (unsigned long long)snap.rates.rx_bps,
               (unsigned long long)snap.rates.tx_bps);
        printf("  }\n");
        printf("}\n");
    } else {
        printf("=== NetStats Snapshot #%llu (Interval: %u ms) ===\n",
               (unsigned long long)snap.sample_seq, (unsigned int)snap.interval_ms);
        printf("Direction     Packets             Bytes               Rate (PPS)      Throughput\n");
        printf("---------     -----------------   -----------------   -------------   -------------\n");
        printf("RX            %-17llu   %-17llu   %-13llu   %.2f Mbps\n",
               (unsigned long long)snap.cumulative.rx_packets,
               (unsigned long long)snap.cumulative.rx_bytes,
               (unsigned long long)snap.rates.rx_pps,
               (double)(snap.rates.rx_bps * 8) / 1000000.0);
        printf("TX            %-17llu   %-17llu   %-13llu   %.2f Mbps\n",
               (unsigned long long)snap.cumulative.tx_packets,
               (unsigned long long)snap.cumulative.tx_bytes,
               (unsigned long long)snap.rates.tx_pps,
               (double)(snap.rates.tx_bps * 8) / 1000000.0);
        printf("\nProtocol Breakdown:\n");
        printf("Protocol      Packets             Bytes\n");
        printf("--------      -----------------   -----------------\n");
        printf("TCP           %-17llu   %-17llu\n",
               (unsigned long long)snap.cumulative.tcp.packets,
               (unsigned long long)snap.cumulative.tcp.bytes);
        printf("UDP           %-17llu   %-17llu\n",
               (unsigned long long)snap.cumulative.udp.packets,
               (unsigned long long)snap.cumulative.udp.bytes);
        printf("ICMP          %-17llu   %-17llu\n",
               (unsigned long long)snap.cumulative.icmp.packets,
               (unsigned long long)snap.cumulative.icmp.bytes);
        printf("Other         %-17llu   %-17llu\n",
               (unsigned long long)snap.cumulative.other.packets,
               (unsigned long long)snap.cumulative.other.bytes);
    }
    return 0;
}

static int cmd_summary(int fd)
{
    struct netstats_snapshot snap;
    memset(&snap, 0, sizeof(snap));

    if (ioctl(fd, NETSTATS_IOC_GET_STATS, &snap) < 0) {
        perror("ioctl(NETSTATS_IOC_GET_STATS)");
        return 1;
    }

    printf("RX: %llu pkts (%llu B, %llu pps) | "
           "TX: %llu pkts (%llu B, %llu pps) | "
           "TCP: %llu | UDP: %llu | ICMP: %llu\n",
           (unsigned long long)snap.cumulative.rx_packets,
           (unsigned long long)snap.cumulative.rx_bytes,
           (unsigned long long)snap.rates.rx_pps,
           (unsigned long long)snap.cumulative.tx_packets,
           (unsigned long long)snap.cumulative.tx_bytes,
           (unsigned long long)snap.rates.tx_pps,
           (unsigned long long)snap.cumulative.tcp.packets,
           (unsigned long long)snap.cumulative.udp.packets,
           (unsigned long long)snap.cumulative.icmp.packets);
    return 0;
}

static int cmd_reset(int fd)
{
    if (ioctl(fd, NETSTATS_IOC_RESET_STATS) < 0) {
        perror("ioctl(NETSTATS_IOC_RESET_STATS)");
        return 1;
    }
    printf("Successfully reset kernel statistics counters.\n");
    return 0;
}

static int cmd_interval(int fd, uint32_t ms)
{
    __u32 interval = (__u32)ms;
    if (ioctl(fd, NETSTATS_IOC_SET_INTERVAL, &interval) < 0) {
        perror("ioctl(NETSTATS_IOC_SET_INTERVAL)");
        return 1;
    }
    printf("Successfully updated sampling interval to %u ms.\n", (unsigned int)ms);
    return 0;
}

static int cmd_watch(int fd, int max_count)
{
    int count = 0;
    struct pollfd pfd;
    pfd.fd = fd;
    pfd.events = POLLIN;

    printf("Watching /dev/netstats (poll mode). Press Ctrl+C to exit...\n");
    while (max_count <= 0 || count < max_count) {
        int ret = poll(&pfd, 1, 3000);
        if (ret < 0) {
            if (errno == EINTR)
                break;
            perror("poll");
            return 1;
        } else if (ret == 0) {
            printf("[poll timeout: no new sample ready]\n");
            continue;
        }

        cmd_summary(fd);
        count++;
    }
    return 0;
}

int main(int argc, char **argv)
{
    if (argc < 2) {
        print_usage(argv[0]);
        return 1;
    }

    if (strcmp(argv[1], "--help") == 0 || strcmp(argv[1], "-h") == 0) {
        print_usage(argv[0]);
        return 0;
    }

    int fd = open_device(O_RDWR);
    if (fd < 0) {
        return 1;
    }

    int rc = 0;
    if (strcmp(argv[1], "--info") == 0) {
        rc = cmd_info(fd);
    } else if (strcmp(argv[1], "--stats") == 0) {
        rc = cmd_stats(fd, 0);
    } else if (strcmp(argv[1], "--json") == 0) {
        rc = cmd_stats(fd, 1);
    } else if (strcmp(argv[1], "--summary") == 0) {
        rc = cmd_summary(fd);
    } else if (strcmp(argv[1], "--reset") == 0) {
        rc = cmd_reset(fd);
    } else if (strcmp(argv[1], "--interval") == 0) {
        if (argc < 3) {
            fprintf(stderr, "Error: --interval requires an argument in milliseconds (250 - 5000)\n");
            rc = 1;
        } else {
            uint32_t ms = (uint32_t)strtoul(argv[2], NULL, 10);
            rc = cmd_interval(fd, ms);
        }
    } else if (strcmp(argv[1], "--watch") == 0) {
        int max_count = 0;
        if (argc >= 3) {
            max_count = atoi(argv[2]);
        }
        rc = cmd_watch(fd, max_count);
    } else if (strcmp(argv[1], "--help") == 0) {
        print_usage(argv[0]);
    } else {
        fprintf(stderr, "Unknown option: %s\n", argv[1]);
        print_usage(argv[0]);
        rc = 1;
    }

    close(fd);
    return rc;
}
