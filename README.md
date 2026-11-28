# NetStats — Linux Kernel Network Traffic Statistics Monitor

NetStats is a lightweight Linux network traffic monitoring system powered by a custom Linux kernel module.

## Architecture

```
Host OS (Windows / Linux)
    |
    | VirtualBox + Vagrant
    v
Ubuntu Server 24.04 VM
    |
    +-- Netfilter IPv4 LOCAL_IN hook
    |
    +-- Netfilter IPv4 LOCAL_OUT hook
    v
NetStats Kernel Module
    |
    +-- Packet classification (TCP, UDP, ICMP, Other)
    +-- RX/TX counters & Byte counters
    +-- Sampling timer
    v
/dev/netstats (Character Device: IOCTL / READ / POLL)
    |
    v
Python Monitoring Backend (0.0.0.0:8080)
    |
    v
Web Dashboard (http://localhost:8080)
```

## Quick Start

### 1. Start the VM (from Host)
```bash
vagrant up --provider=virtualbox
vagrant ssh
```

### 2. Inside the VM
```bash
cd /vagrant
./scripts/build.sh
./scripts/load.sh
./scripts/start-dashboard.sh
```

Open your browser at [http://localhost:8080](http://localhost:8080).

### 3. Generate Traffic (in another guest terminal)
```bash
vagrant ssh
cd /vagrant
python3 tools/traffic_gen.py --protocol all --duration 20
```
