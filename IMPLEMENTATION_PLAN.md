# NetStats — Staged Implementation Plan

This document outlines the step-by-step engineering roadmap for building the **NetStats** Linux Kernel Network Traffic Statistics Monitor, mapped directly to the technical specifications defined in [PLAN.md](PLAN.md).

---

## Architecture Summary

```
Host (Windows / Linux / macOS)
  └─ Browser (http://localhost:8080)
  └─ Vagrant + VirtualBox
       └─ Ubuntu Server 24.04 LTS VM
            ├─ Netfilter IPv4 Hooks (LOCAL_IN, LOCAL_OUT)
            ├─ NetStats Kernel Module (Classification, Atomic Counters, Sampling Timer)
            ├─ Character Device: /dev/netstats (IOCTL, Read, Poll)
            ├─ Python Backend Server (0.0.0.0:8080)
            ├─ Web Dashboard (HTML5 / Canvas / Vanilla JS)
            └─ Traffic Generator (TCP, UDP, ICMP on 127.0.0.1)
```

---

## Staged Roadmap

```mermaid
flowchart TD
    S1[Stage 1: VM Provisioning & Verification] --> S2[Stage 2: Shared UAPI Header & CLI Stub]
    S2 --> S3[Stage 3: Minimal Kernel Module & Char Dev]
    S3 --> S4[Stage 4: Netfilter Hooks & Packet Classification]
    S4 --> S5[Stage 5: Sampling Kernel Timer & Poll Mechanism]
    S5 --> S6[Stage 6: Python Kernel Client & REST API]
    S6 --> S7[Stage 7: Web Dashboard]
    S6 --> S8[Stage 8: Traffic Generator]
    S7 --> S9[Stage 9: End-to-End Testing & Performance Evaluation]
    S8 --> S9
```

---

## Stage 1: VM Provisioning & Environment Validation
- **Objective**: Ensure the Ubuntu 24.04 guest VM spins up cleanly and provides matching kernel headers for out-of-tree module compilation.
- **Key Tasks**:
  1. Boot guest via `vagrant up --provider=virtualbox`.
  2. Verify guest kernel release (`uname -r`) and presence of `/lib/modules/$(uname -r)/build`.
  3. Validate installation of `build-essential`, `gcc`, `make`, `python3`, `python3-venv`.
  4. Verify udev rules (`/etc/udev/rules.d/99-netstats.rules`) and `netstats` group membership for `vagrant`.
- **Verification**:
  - `vagrant ssh -c "ls -la /lib/modules/$(uname -r)/build"` exits 0.
- **Checkpoint Commit**: `ci(vm): verify vagrant provisioning and kernel build environment`

---

## Stage 2: Shared UAPI Header & User-Space CLI Debugger
- **Objective**: Establish the binary interface (ABI) contract between the kernel module and user-space applications (C CLI and Python backend).
- **Files**:
  - `include/netstats_uapi.h`
  - `tools/netstats_cli.c`
- **Key Specifications**:
  - Fixed-width Linux integer types (`__u64`, `__u32`).
  - `struct netstats_counters`: RX/TX packets and bytes; TCP, UDP, ICMP, and Other protocol breakdown.
  - `struct netstats_snapshot`: snapshot timestamp (nanoseconds or jiffies/timespec64), cumulative counters, current rates (PPS, BPS), sampling interval.
  - `struct netstats_info`: driver version, ABI version, supported protocols, min/max configurable interval.
  - IOCTL codes using standard macros (`_IOR`, `_IOW`, `_IO`):
    - `NETSTATS_IOC_MAGIC = 'N'`
    - `NETSTATS_GET_STATS`
    - `NETSTATS_RESET_STATS`
    - `NETSTATS_SET_INTERVAL`
    - `NETSTATS_GET_INFO`
  - C CLI tool (`tools/netstats_cli.c`) to query info, fetch stats, reset counters, or set sampling intervals directly from the shell for rapid driver verification.
- **Verification**:
  - Compile `netstats_cli.c` cleanly with `-Wall -Wextra -Werror`.
- **Checkpoint Commit**: `feat(uapi): define shared kernel-user ABI and CLI debugging utility`

---

## Stage 3: Minimal Kernel Module & Character Device (`/dev/netstats`)
- **Objective**: Create a loadable kernel module that registers and deregisters `/dev/netstats` with safe permissions and clean resource unwinding.
- **Files**:
  - `kernel/netstats.h`
  - `kernel/netstats_main.c`
  - `kernel/netstats_device.c`
  - `kernel/Makefile`
- **Key Specifications**:
  - Dynamic major/minor allocation using `alloc_chrdev_region()`.
  - Class creation (`class_create`) and device node creation (`device_create`) with name `netstats`.
  - Character device operations (`file_operations`):
    - `open()`: validate device access, reference count.
    - `release()`: release context.
    - `unlocked_ioctl()`: implement skeleton handling for `NETSTATS_GET_INFO`.
  - Robust unwind path on failure in `netstats_init()` and comprehensive cleanup in `netstats_exit()`.
- **Verification**:
  - Build via `./scripts/build.sh`.
  - Run `./scripts/load.sh`, verify `/dev/netstats` exists with mode `0660` and group `netstats`.
  - Execute `netstats_cli --info`.
  - Run `./scripts/unload.sh`, confirm `/dev/netstats` disappears and `dmesg` confirms clean exit.
- **Checkpoint Commit**: `feat(kernel): implement character device driver and module lifecycle`

---

## Stage 4: Netfilter Hooks & Safe Packet Classification
- **Objective**: Instrument Linux network stack using Netfilter hooks to intercept IPv4 packets, classify by protocol, and atomically update metrics.
- **Files**:
  - `kernel/netstats_netfilter.c`
  - `kernel/netstats_stats.c`
- **Key Specifications**:
  - Register hooks using `nf_register_net_hook()` on:
    1. `NF_INET_LOCAL_IN`: packets destined for local sockets (RX).
    2. `NF_INET_LOCAL_OUT`: packets generated locally (TX).
  - Hook callback logic:
    1. Check `skb` validity and ensure IPv4 network header is accessible (`ip_hdr(skb)`).
    2. Safely read protocol field (`iph->protocol`):
       - `IPPROTO_TCP`
       - `IPPROTO_UDP`
       - `IPPROTO_ICMP`
       - Fallback to Other.
    3. Read packet length (`skb->len`).
    4. Update atomic counters (`atomic64_add`, `atomic64_inc`) for RX/TX and protocol buckets.
    5. Always return `NF_ACCEPT` (never drop or mangle packets).
    6. No sleeping locks in Netfilter callback context.
  - Implement `NETSTATS_GET_STATS` and `NETSTATS_RESET_STATS` IOCTL handlers.
- **Verification**:
  - Load module. Generate ICMP ping, TCP curl, UDP datagrams.
  - Run `netstats_cli --stats` and verify corresponding counters increment.
- **Checkpoint Commit**: `feat(kernel): add netfilter hooks and atomic packet classification`

---

## Stage 5: Sampling Kernel Timer, Rate Calculations & Polling
- **Objective**: Calculate periodic throughput (PPS, BPS) inside the kernel and notify user-space readers via `poll()`.
- **Files**:
  - `kernel/netstats_timer.c`
- **Key Specifications**:
  - Periodic `struct timer_list` using `timer_setup()` and `mod_timer()`.
  - Default 1000 ms interval; configurable between 250 ms and 5000 ms via `NETSTATS_SET_INTERVAL`.
  - Timer callback:
    - Computes delta between current and previous sample.
    - Computes RX/TX packets-per-second (PPS) and bytes-per-second (BPS).
    - Protects shared snapshot with lightweight spinlock or seqlock.
    - Wakes up waiting readers on `wait_queue_head_t`.
  - Implement `poll()` file operation in `netstats_device.c` to signal `EPOLLIN | EPOLLRDNORM` when a new periodic sample is ready.
  - Implement `read()` returning the latest `struct netstats_snapshot`.
  - Synchronous timer shutdown on module exit (`del_timer_sync` / `timer_shutdown_sync`).
- **Verification**:
  - Generate steady loopback traffic, verify rates reported via `netstats_cli --watch`.
  - Verify timer changes dynamically via `netstats_cli --set-interval 500`.
- **Checkpoint Commit**: `feat(kernel): add periodic sampling timer, rate calculation, and poll support`

---

## Stage 6: Python Kernel Client & REST API Backend
- **Objective**: Build a clean, dependency-free HTTP server that interfaces with `/dev/netstats` and serves metrics over JSON endpoints.
- **Files**:
  - `backend/kernel_client.py`
  - `backend/api.py`
  - `backend/server.py`
- **Key Specifications**:
  - Virtual environment usage (`.venv`) and all imports at the top of every file.
  - `kernel_client.py`:
    - Opens `/dev/netstats`.
    - Dispatches IOCTLs using `fcntl.ioctl` and binary unpacking via `struct.unpack`.
    - Handles device errors gracefully, returning explicit error states without faking metrics.
  - `api.py` / `server.py`:
    - Python `http.server` listening on `0.0.0.0:8080`.
    - Endpoints:
      - `GET /`: Serves static dashboard (`dashboard/index.html`).
      - `GET /api/stats`: Current snapshot (cumulative counters, rates, timestamp).
      - `GET /api/history`: Rolling ring buffer (last 60 samples).
      - `GET /api/health`: Health status of driver, device node, and backend.
      - `POST /api/reset`: Triggers `NETSTATS_RESET_STATS` IOCTL.
      - `POST /api/config`: Updates sampling interval via `NETSTATS_SET_INTERVAL` IOCTL.
- **Verification**:
  - Start `./scripts/start-dashboard.sh`.
  - Query `curl -s http://localhost:8080/api/health` and `/api/stats`.
- **Checkpoint Commit**: `feat(backend): implement python ioctl client and http json api`

---

## Stage 7: Real-Time Web Observability Dashboard
- **Objective**: Create a responsive, dark-themed dashboard using vanilla HTML5, CSS, and Canvas to display live metrics without external dependencies.
- **Files**:
  - `dashboard/index.html`
  - `dashboard/styles.css`
  - `dashboard/app.js`
- **Key Specifications**:
  - Responsive dark UI with clear typography and status indicators.
  - Overview cards:
    - Total RX/TX packets & bytes.
    - Live throughput (Mbps) & packet rate (PPS).
  - Canvas Charts (pure vanilla JS, zero CDN/npm bloat):
    - Real-time rolling timeline (60 seconds) for RX/TX throughput and PPS.
    - Protocol distribution bar/donut visualizer (TCP, UDP, ICMP, Other).
  - Controls:
    - Reset statistics button (triggers `POST /api/reset`).
    - Polling interval selector & toggle pause/resume.
    - Clear visual warning banner when driver is disconnected or unloaded.
- **Verification**:
  - Open `http://localhost:8080` in host browser; confirm real-time updates and responsive rendering.
- **Checkpoint Commit**: `feat(dashboard): build responsive dark-themed live monitoring dashboard`

---

## Stage 8: Automated Local Traffic Generator
- **Objective**: Provide a local, offline traffic generator to test TCP, UDP, and ICMP workloads and observe their effects on the dashboard.
- **Files**:
  - `tools/traffic_gen.py`
- **Key Specifications**:
  - Pure loopback (127.0.0.1) execution without external internet requirements.
  - CLI flags:
    - `--protocol`: `tcp`, `udp`, `icmp`, or `all`
    - `--duration`: run duration in seconds
    - `--rate` / `--count`: packet rate or packet count
  - Workloads:
    - TCP: local echo/discard socket loop transferring data streams.
    - UDP: local datagram sender/receiver.
    - ICMP: controlled execution of local `ping -c <count> 127.0.0.1`.
    - All: multithreaded execution of all three simultaneously.
- **Verification**:
  - Run `python3 tools/traffic_gen.py --protocol all --duration 10`.
  - Confirm dashboard cards show proportional increases in TCP, UDP, and ICMP metrics.
- **Checkpoint Commit**: `feat(tools): add loopback tcp, udp, and icmp traffic generator`

---

## Stage 9: End-to-End Reliability, Stress Testing & Performance Evaluation
- **Objective**: Rigorously test the entire system under load, verify clean teardown, and document performance impact.
- **Key Tasks**:
  1. Automated end-to-end verification via `./scripts/run-demo.sh`.
  2. Module lifecycle stress test: load/unload loop (20 iterations) while checking for memory leaks or kernel warnings (`dmesg`).
  3. Reset-under-load test: trigger reset while high-throughput traffic is running.
  4. Performance evaluation: measure system CPU and throughput with module loaded vs unloaded.
  5. Document complete results and setup instructions in `README.md`.
- **Verification**:
  - Clean `dmesg` output (no kernel panics, slab leaks, or warnings).
  - All test requirements in [PLAN.md](PLAN.md) Section 13 satisfied.
- **Checkpoint Commit**: `docs: add performance evaluation results and final documentation`
