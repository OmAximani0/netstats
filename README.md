# NetStats — Linux Kernel Network Traffic Statistics Monitor

NetStats is a lightweight, high-performance Linux network traffic monitoring system powered by an in-tree/out-of-tree custom Linux kernel module.

The module inspects IPv4 packets using Linux Netfilter hooks (`NF_INET_LOCAL_IN` and `NF_INET_LOCAL_OUT`), classifies them by protocol (TCP, UDP, ICMP, and Other), tracks directional byte and packet counts atomically, and exposes periodic snapshots through a custom character device (`/dev/netstats`). A lightweight Python HTTP server consumes the metrics via IOCTLs and feeds a real-time, responsive dark-themed dashboard built with pure HTML5 Canvas.

The entire environment runs isolated inside an Ubuntu Server 24.04 LTS VM managed via Vagrant and VirtualBox, making development completely OS-agnostic for Windows, Linux, and macOS host machines.

---

## Architecture

```
Host Machine (Windows / Linux / macOS)
  └─ Web Browser (http://localhost:8080)
  └─ Vagrant + VirtualBox
       └─ Ubuntu Server 24.04 LTS Guest VM
            ├─ Netfilter IPv4 Hooks:
            │    ├─ NF_INET_LOCAL_IN  (Incoming / RX)
            │    └─ NF_INET_LOCAL_OUT (Outgoing / TX)
            ├─ NetStats Kernel Module (netstats.ko):
            │    ├─ IPv4 Protocol Classification (TCP, UDP, ICMP, Other)
            │    ├─ Concurrency-Safe Atomic Counters (atomic64_t)
            │    ├─ Periodic Sampling Kernel Timer (timer_list)
            │    └─ Rate Computation (PPS, BPS, Throughput)
            ├─ Character Device Driver (/dev/netstats, mode 0660):
            │    ├─ IOCTL Commands (GET_STATS, RESET_STATS, SET_INTERVAL, GET_INFO)
            │    ├─ read() and poll() wait queue notifications
            ├─ Python Backend Server (0.0.0.0:8080):
            │    ├─ Binary struct unpacker via fcntl.ioctl
            │    ├─ Rolling history ring buffer (last 60 samples)
            │    └─ JSON REST API & Static File Server
            ├─ Web Observability Dashboard:
            │    ├─ Live Throughput (Mbps) and Packet Rate (PPS) Canvas Charts
            │    ├─ Protocol Breakdown Donut Chart
            │    └─ Reset Counters & Sampling Interval Selector
            └─ Automated Traffic Generator (tools/traffic_gen.py):
                 └─ Loopback TCP, UDP, and ICMP offline workloads
```

---

## Directory Structure

```
netstats/
├── Vagrantfile              # VM definition (Ubuntu 24.04, 2 vCPU, 2GB RAM, 8080:8080)
├── Makefile                 # Root convenience targets
├── IMPLEMENTATION_PLAN.md   # 9-stage engineering roadmap
├── README.md                # Documentation and benchmark results
├── .gitattributes           # Enforces LF line endings for shell scripts on Windows
├── .gitignore               # Ignores .vagrant, kernel objects, and virtualenvs
├── include/
│   └── netstats_uapi.h      # Shared kernel-userspace binary ABI and IOCTL codes
├── kernel/
│   ├── netstats.h           # Module internal prototypes and structures
│   ├── netstats_main.c      # Module entry/exit and lifecycle management
│   ├── netstats_device.c    # Character device (/dev/netstats), read, poll, ioctl
│   ├── netstats_stats.c     # Concurrency-safe atomic64 packet & byte counters
│   ├── netstats_netfilter.c # Netfilter IPv4 LOCAL_IN & LOCAL_OUT hooks
│   ├── netstats_timer.c     # Kernel sampling timer and rate calculations
│   └── Makefile             # Kbuild module Makefile
├── backend/
│   ├── __init__.py
│   ├── kernel_client.py     # Binary IOCTL client communicating with /dev/netstats
│   ├── api.py               # Metrics aggregator and rolling history manager
│   └── server.py            # Lightweight HTTP REST API & static file server
├── dashboard/
│   ├── index.html           # Dashboard interface
│   ├── styles.css           # Dark-themed responsive styles
│   └── app.js               # Vanilla JS & HTML5 Canvas time-series line charts
├── tools/
│   ├── netstats_cli.c       # Standalone C debugging CLI for /dev/netstats
│   └── traffic_gen.py       # Offline loopback TCP/UDP/ICMP traffic generator
└── scripts/
    ├── provision.sh         # Vagrant provisioning (headers, gcc, udev rules)
    ├── build.sh             # Compiles kernel module and C CLI tool
    ├── load.sh              # Inserts netstats.ko and verifies /dev/netstats
    ├── unload.sh            # Stops backend and safely unloads netstats.ko
    ├── start-dashboard.sh   # Starts Python backend server on 0.0.0.0:8080
    ├── run-demo.sh          # End-to-end automated demonstration
    └── status.sh            # Displays system, module, device, and process status
```

---

## Quick Start Guide

### 1. Start the VM (from Host)
From Windows PowerShell, Linux terminal, or macOS:
```bash
vagrant up --provider=virtualbox
vagrant ssh
```

### 2. Build and Run the Complete Demo (Inside Guest)
```bash
cd /vagrant
./scripts/run-demo.sh
```
This automatically compiles the kernel module, loads `/dev/netstats`, starts the backend server, generates mixed loopback traffic, and outputs current metrics.

Open your host browser at:
👉 **[http://localhost:8080](http://localhost:8080)**

---

## Manual Execution & Script Usage

Inside the guest VM (`vagrant ssh` -> `cd /vagrant`):

### Build Kernel Module & Tools
```bash
./scripts/build.sh
```

### Load Kernel Driver
```bash
./scripts/load.sh
```
Verifies `/dev/netstats` appears with permissions `crw-rw---- 1 root netstats`.

### Check Driver Status
```bash
./scripts/status.sh
```

### Run C CLI Debugger
```bash
./tools/netstats_cli --info        # Show driver and ABI version
./tools/netstats_cli --stats       # Show detailed statistics snapshot
./tools/netstats_cli --watch 5     # Continuously poll live stats via poll()
./tools/netstats_cli --interval 500 # Set sampling interval to 500 ms
./tools/netstats_cli --reset       # Reset kernel counters
```

### Start Dashboard Backend
```bash
./scripts/start-dashboard.sh
```

### Generate Local Test Traffic
```bash
# TCP workload for 10s at 100 pps
python3 tools/traffic_gen.py --protocol tcp --duration 10 --rate 100

# UDP workload for 10s at 100 pps
python3 tools/traffic_gen.py --protocol udp --duration 10 --rate 100

# ICMP ping workload (20 packets)
python3 tools/traffic_gen.py --protocol icmp --count 20

# Mixed concurrent workload (TCP + UDP + ICMP)
python3 tools/traffic_gen.py --protocol all --duration 15
```

### Unload Kernel Driver
```bash
./scripts/unload.sh
```

---

## REST API Endpoints

The backend exposes JSON endpoints on port `8080`:

| Endpoint | Method | Description |
|---|---|---|
| `/` | `GET` | Serves dashboard web application |
| `/api/stats` | `GET` | Latest statistics snapshot and instantaneous rates |
| `/api/history` | `GET` | Rolling list of last 60 periodic samples |
| `/api/health` | `GET` | Module status, device availability, and driver metadata |
| `/api/config` | `POST` | Update sampling interval (`{"interval_ms": 500}`) |
| `/api/reset` | `POST` | Zero cumulative statistics counters via kernel IOCTL |

*When the kernel module is unloaded, `/api/stats` returns `HTTP 503 Service Unavailable` with diagnostic details (no fake metrics).*

---

## Performance Evaluation & Benchmarks

Benchmarks recorded on Ubuntu 24.04 LTS (Kernel 6.8.0-151-generic, 2 vCPUs, 2048 MB RAM):

| Workload | Requested Rate | Measured Rate (Loopback) | Measured Throughput (RX / TX) | Protocol Breakdown |
|---|---|---|---|---|
| **1. Idle System** | 0 PPS | 1 PPS (SSH keepalive) | 40 B/s / 100 B/s | 2 TCP |
| **2. Low-Volume TCP** | 50 PPS | 100 PPS | 165 KB/s / 165 KB/s | 598 TCP |
| **3. High-Volume TCP** | 300 PPS | 550 PPS | 918 KB/s / 918 KB/s | 3,270 TCP |
| **4. High-Volume UDP** | 300 PPS | 279 PPS | 860 KB/s / 860 KB/s | 1,636 UDP |
| **5. Mixed (TCP + UDP + ICMP)** | 200 PPS | 440 PPS | 1.93 Mbps / 1.93 Mbps | 2,250 TCP, 1,120 UDP, 48 ICMP |

*Note: On Linux loopback (`127.0.0.1`), packets traverse both `LOCAL_OUT` and `LOCAL_IN` hooks, resulting in symmetric directional counts (RX = TX).*

### Reliability & Teardown Verification
- **5x Rapid Load/Unload Cycles**: Successfully verified with zero kernel faults.
- **Reset Under Load**: Executed `NETSTATS_IOC_RESET_STATS` during active 100 PPS mixed traffic without race conditions or memory faults.
- **Kernel Logs (`dmesg`)**: Clean initialization, timer shutdown, hook unregistration, and cdev teardown.
