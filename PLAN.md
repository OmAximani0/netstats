
# NetStats — Linux Kernel Network Traffic Statistics Monitor

## 1. Project Objective

Build a lightweight Linux network traffic monitoring system powered by a custom Linux kernel module.

The kernel module must observe IPv4 network packets through Linux Netfilter hooks, classify them by protocol, maintain packet and byte statistics, and expose aggregated statistics to user space through a custom character device.

A lightweight web dashboard must display the collected statistics in real time.

The project must run inside an isolated Ubuntu VirtualBox virtual machine managed through Vagrant.

The host machine can run Windows or Linux. No Linux installation, kernel module compilation or special networking configuration should be required on the host.

## 2. Primary Requirements

- Actual Linux kernel module written in C.
- Actual Netfilter-based packet instrumentation.
- Custom Linux character device.
- IOCTL-based statistics retrieval and configuration.
- Thread-safe packet and byte counters.
- TCP, UDP, ICMP and other IPv4 protocol classification.
- Incoming and outgoing traffic statistics.
- Lightweight user-space monitoring backend.
- Web dashboard with live metrics and charts.
- Automated local traffic generation.
- Vagrant-managed VirtualBox environment.
- Compatible with Windows and Linux hosts.
- Designed for a host with 8 GB RAM and a 2-core / 4-thread CPU.

Do not replace the kernel implementation with `/proc/net/dev`, `psutil`, `tcpdump`, `netstat`, eBPF-only monitoring or simulated statistics.

## 3. Technology Stack

### Kernel
- Language: C
- Linux kernel module
- Netfilter IPv4 hooks
- Character device driver
- IOCTL
- Atomic counters
- Kernel timer
- Wait queues

### User Space
- Python 3
- Python standard library
- fcntl and struct for IOCTL communication
- http.server for the HTTP backend
- JSON for API responses

### Dashboard
- HTML
- CSS
- Vanilla JavaScript
- Canvas-based charts
- Responsive dark interface

Avoid React, Node.js, databases, Docker and unnecessary dependencies for the initial version.

### Virtualization
- VirtualBox
- Vagrant
- Ubuntu Server 24.04 LTS
- Vagrant synced folder

## 4. Architecture

Implement the following architecture:

Host OS (Windows / Linux)
    |
    | VirtualBox + Vagrant
    |
    v
Ubuntu Server 24.04 VM
    |
    +-- Netfilter IPv4 LOCAL_IN hook
    |
    +-- Netfilter IPv4 LOCAL_OUT hook
    |
    v
NetStats Kernel Module
    |
    +-- Packet classification
    +-- RX/TX counters
    +-- Protocol counters
    +-- Byte counters
    +-- Sampling timer
    |
    v
/dev/netstats
    |
    | IOCTL / READ / POLL
    |
    v
Python Monitoring Backend
    |
    | HTTP / JSON
    |
    v
Web Dashboard
    |
    v
Host browser: http://localhost:8080

All kernel-level functionality must execute inside the Ubuntu VM.

## 5. Kernel Module Implementation

Create a kernel module named `netstats`.

### 5.1 Netfilter Instrumentation

Register two IPv4 Netfilter hooks:

1. NF_INET_LOCAL_IN
2. NF_INET_LOCAL_OUT

Use `nf_register_net_hook()`.

The hooks must be registered against the initial network namespace for the first version.

The hook callback must:

1. Validate that an IPv4 header is accessible.
2. Safely inspect the IPv4 protocol field.
3. Read the packet length.
4. Classify the packet.
5. Update the appropriate counters.
6. Return NF_ACCEPT.

Never modify or drop packets.

Do not inspect payload contents or collect IP addresses.

### 5.2 Packet Classification

Support:

- IPPROTO_TCP
- IPPROTO_UDP
- IPPROTO_ICMP
- Other IPv4 protocols

Maintain separate packet and byte counters for each protocol.

Maintain overall RX and TX packet and byte counters.

Use `skb->len` as the packet-length measurement at the selected hook.

Handle malformed or non-linear skb data safely. Use appropriate packet-header validation before accessing header fields.

### 5.3 Statistics Structure

Create a shared UAPI header defining the statistics structure.

Use fixed-width Linux UAPI integer types.

Include:

- Structure version
- RX packet count
- TX packet count
- RX byte count
- TX byte count
- TCP packet and byte counts
- UDP packet and byte counts
- ICMP packet and byte counts
- Other packet and byte counts
- Snapshot timestamp

Use atomic64_t counters or another appropriate concurrency-safe counter design.

Avoid taking sleeping locks in Netfilter callbacks.

### 5.4 Character Device

Create:

/dev/netstats

Implement:

- open()
- release()
- read()
- unlocked_ioctl()
- poll()

Expose the following commands:

- NETSTATS_GET_STATS
- NETSTATS_RESET_STATS
- NETSTATS_SET_INTERVAL
- NETSTATS_GET_INFO

The GET_STATS command must return a consistent-enough statistics snapshot.

The RESET_STATS command must reset cumulative counters.

The SET_INTERVAL command must validate the requested sampling interval.

The GET_INFO command must expose module and ABI information.

Use copy_to_user() and copy_from_user() safely.

Validate IOCTL argument sizes and values.

Do not expose kernel pointers or internal kernel structures through the userspace interface.

The read() operation should return a fixed-size snapshot structure, with correct file-offset and partial-read handling.

The poll() implementation should notify readers when a new periodic sample is available.

### 5.5 Sampling Timer

Use a kernel timer for periodic sampling.

Default interval: 1000 milliseconds.

The timer must:

- Calculate the difference between the current and previous packet counters.
- Calculate packets-per-second and bytes-per-second.
- Update the latest sample.
- Wake waiting readers through a wait queue.
- Schedule the next timer execution.

Use appropriate locking for sampling state.

Do not perform expensive operations inside the timer callback.

Validate interval limits, with a reasonable minimum of 250 ms and maximum of 5000 ms.

### 5.6 Resource Cleanup

On module unload:

1. Stop the timer using an appropriate synchronous timer shutdown mechanism.
2. Unregister Netfilter hooks.
3. Remove the character device.
4. Destroy the device class.
5. Destroy the device number allocation.
6. Release allocated memory.

Initialization must handle partial failures and unwind previously allocated resources.

The module must unload cleanly without kernel warnings or dangling hooks.

### 5.7 Device Permissions

Create an appropriate udev rule for /dev/netstats.

Use a restricted device group and mode 0660.

Ensure the Vagrant user can access the device without running the entire dashboard backend as root.

## 6. Python Backend

Implement a lightweight backend using Python standard-library modules.

Suggested structure:

backend/
    server.py
    kernel_client.py
    api.py

### kernel_client.py

Responsibilities:

- Open /dev/netstats.
- Retrieve statistics using IOCTL.
- Handle device errors.
- Convert binary structures into Python dictionaries.
- Retrieve sampling history.
- Send reset and configuration commands.

Use the exact binary layout and IOCTL numbers defined by the shared UAPI header.

Do not duplicate structure definitions inconsistently across C and Python.

### server.py

Responsibilities:

- Start the HTTP server.
- Serve dashboard static files.
- Expose API endpoints.
- Manage shutdown cleanly.

Bind to 0.0.0.0:8080 inside the guest.

### API Endpoints

GET /
Serve the dashboard.

GET /api/stats
Return the latest statistics snapshot.

GET /api/history
Return recent sampling history.

POST /api/reset
Reset cumulative kernel statistics.

GET /api/health
Return backend and kernel-module health information.

POST /api/config
Update the sampling interval.

API responses must be JSON.

Return appropriate HTTP status codes when the kernel module is unavailable or an operation fails.

Never silently generate fake metrics when the module cannot be accessed.

## 7. Dashboard

Create a responsive, dark-themed network observability dashboard.

Suggested structure:

dashboard/
    index.html
    styles.css
    app.js

### Overview Cards

Display:

- Total RX packets
- Total TX packets
- Total RX bytes
- Total TX bytes
- RX packets per second
- TX packets per second
- RX throughput in Mbps
- TX throughput in Mbps

### Protocol Distribution

Display:

- TCP packets
- UDP packets
- ICMP packets
- Other packets

Use a protocol distribution chart.

### Traffic History

Display:

- RX throughput over time
- TX throughput over time
- RX packet rate
- TX packet rate

Use a rolling history of approximately 60 samples.

### Activity Information

Show:

- Latest statistics update
- Current sampling interval
- Kernel module status
- Backend status

### Controls

Implement:

- Reset statistics button
- Sampling interval selector
- Start/stop dashboard polling

Reset must invoke the actual kernel IOCTL through the backend.

Polling must not reset counters.

Use one-second polling by default.

Show a clear error state if the module becomes unavailable.

Do not introduce fake/demo metrics.

## 8. Traffic Generator

Implement a local traffic generator using Python.

Suggested structure:

tools/
    traffic_gen.py

Support:

### TCP
Start a local TCP server and client.

Transfer a configurable amount of data through 127.0.0.1.

### UDP
Start a local UDP receiver and send configurable datagrams.

### ICMP
Use the system ping command against 127.0.0.1 when available.

### Mixed Traffic
Allow all supported workloads to run together.

Example commands:

python3 tools/traffic_gen.py --protocol tcp --duration 10

python3 tools/traffic_gen.py --protocol udp --duration 10

python3 tools/traffic_gen.py --protocol icmp --count 20

python3 tools/traffic_gen.py --protocol all --duration 15

The generator must not require external internet access.

Print workload information and completion status.

## 9. Vagrant and VirtualBox Environment

Create a Vagrantfile in the project root.

Use:

- Base box: bento/ubuntu-24.04
- Provider: VirtualBox
- RAM: 2048 MB
- CPUs: 2
- GUI: Disabled
- Network: NAT
- Dashboard forwarding: Guest port 8080 to host port 8080
- Host binding: 127.0.0.1

Share the project root with the guest at /vagrant.

Example configuration:

Vagrant.configure("2") do |config|
  config.vm.box = "bento/ubuntu-24.04"
  config.vm.hostname = "netstats-vm"

  config.vm.network "forwarded_port",
    guest: 8080,
    host: 8080,
    host_ip: "127.0.0.1",
    auto_correct: true

  config.vm.synced_folder ".", "/vagrant"

  config.vm.provider "virtualbox" do |vb|
    vb.name = "NetStats-VM"
    vb.memory = 2048
    vb.cpus = 2
    vb.gui = false
  end

  config.vm.provision "shell",
    path: "scripts/provision.sh"
end

### Provisioning Script

Create scripts/provision.sh.

Install:

- build-essential
- gcc
- make
- Python 3
- matching Linux kernel headers

Check that /lib/modules/$(uname -r)/build exists.

Do not assume the host kernel headers are usable inside the guest.

If matching guest headers are unavailable, provide a clear recovery procedure to install the matching headers and reboot the VM.

Create the device access group and configure the udev rule.

The provisioning script must be safe to execute more than once.

## 10. Build and Runtime Scripts

Provide:

scripts/build.sh
scripts/load.sh
scripts/unload.sh
scripts/start-dashboard.sh
scripts/run-demo.sh
scripts/status.sh

### build.sh

- Verify guest kernel headers.
- Compile the kernel module using the standard kernel module Makefile.
- Build all required C user-space tools.
- Stop on compilation errors.

### load.sh

- Load the module with insmod or modprobe.
- Verify /dev/netstats exists.
- Verify module registration.
- Report failures clearly.

### unload.sh

- Stop the dashboard if managed by the script.
- Unload the module.
- Verify device removal.
- Report errors.

### start-dashboard.sh

- Start the Python backend.
- Provide clear startup information.
- Avoid running as root.
- Support clean shutdown.

### run-demo.sh

- Verify that the module is loaded.
- Start the dashboard backend.
- Generate TCP, UDP and ICMP traffic.
- Print instructions for viewing the dashboard.

### status.sh

Display:

- Guest kernel version
- Module loaded status
- Character device status
- Dashboard process status
- Current statistics

## 11. Recommended Repository Structure

netstats/
|
+-- Vagrantfile
+-- README.md
+-- Makefile
+-- .gitignore
|
+-- kernel/
|   +-- netstats_main.c
|   +-- netstats_netfilter.c
|   +-- netstats_device.c
|   +-- netstats_stats.c
|   +-- netstats_timer.c
|   +-- netstats.h
|   +-- Makefile
|
+-- include/
|   +-- netstats_uapi.h
|
+-- backend/
|   +-- server.py
|   +-- kernel_client.py
|   +-- api.py
|
+-- dashboard/
|   +-- index.html
|   +-- styles.css
|   +-- app.js
|
+-- tools/
|   +-- traffic_gen.py
|   +-- netstats_cli.c
|
+-- scripts/
    +-- provision.sh
    +-- build.sh
    +-- load.sh
    +-- unload.sh
    +-- start-dashboard.sh
    +-- run-demo.sh
    +-- status.sh

Keep kernel implementation separated into logical files.

Do not create unnecessary abstractions or excessive files.

## 12. Build and Execution Workflow

From Windows PowerShell or a Linux terminal:

1. Install VirtualBox.
2. Install Vagrant.
3. Open the project directory.
4. Run:

vagrant up --provider=virtualbox

Connect:

vagrant ssh

Inside the guest:

cd /vagrant

./scripts/build.sh

./scripts/load.sh

./scripts/start-dashboard.sh

Open the host browser:

http://localhost:8080

Open another guest terminal:

vagrant ssh

cd /vagrant

python3 tools/traffic_gen.py --protocol all --duration 20

Observe the dashboard.

Shutdown the VM from the host:

vagrant halt

Destroy the VM when no longer needed:

vagrant destroy

The project source must remain on the host so destroying the VM does not delete the source code.

## 13. Testing Requirements

### Kernel Module Tests

- Module loads successfully.
- Module unloads successfully.
- Both Netfilter hooks register successfully.
- Both hooks unregister successfully.
- Character device appears.
- Character device disappears after unloading.
- IOCTL commands work.
- Invalid IOCTL values are rejected.
- Reset works.
- Sampling interval validation works.
- Module can be reloaded repeatedly.

### Packet Classification Tests

Generate individual TCP, UDP and ICMP workloads.

Verify that their corresponding counters increase.

Verify that byte counters increase.

Verify that unrelated protocol counters do not incorrectly increase for the tested workload.

### Direction Tests

Generate loopback traffic.

Verify that outgoing and incoming directional counters increase.

Document that a loopback exchange is observed in both directions.

### Dashboard Tests

- Statistics load.
- Traffic graphs update.
- Protocol distribution changes.
- Reset updates the actual kernel counters.
- Dashboard reports module-unavailable errors.
- Dashboard remains responsive during traffic generation.

### Reliability Tests

- Repeated module loading and unloading.
- Backend restart.
- Dashboard refresh.
- Reset while traffic is active.
- Multiple concurrent traffic generators.
- VM reboot and module reloading.

### Correctness

Do not expect exact packet counts to match application payload sizes.

Account for TCP segmentation, retransmissions, protocol overhead and loopback directionality.

Compare the implementation against independent Linux network diagnostics as a secondary sanity check, not as the source of project metrics.

## 14. Performance Evaluation

Include a small performance experiment.

Run:

1. Idle system.
2. Low-volume TCP workload.
3. High-volume TCP workload.
4. UDP workload.
5. Mixed TCP and UDP workload.

Record:

- Packets per second.
- Bytes per second.
- Protocol distribution.
- Dashboard update latency.
- Kernel module CPU overhead where measurable.

Compare observations with the module loaded and unloaded using identical traffic workloads.

Avoid claiming that the monitoring module has zero overhead.

## 15. Development Constraints

- Must run on x86-64 Windows and Linux hosts with supported VirtualBox and Vagrant installations.
- All kernel development happens inside the guest.
- Do not compile the module against host kernel headers.
- No physical hardware.
- No external network dependency for the demo.
- No Docker.
- No heavyweight databases or monitoring stacks.
- No packet dropping or modification.
- No packet payload collection.
- No fake statistics.
- No dependency on the host's operating system kernel.
- Keep the VM lightweight.
- Prioritize reliable module initialization and cleanup.

Use the running guest kernel's headers and adapt to its supported kernel APIs.

## 16. Two-Day Implementation Priorities

### Day 1 — Kernel and VM

- Set up Vagrant and VirtualBox.
- Provision Ubuntu.
- Verify matching kernel headers.
- Implement Netfilter hooks.
- Implement packet classification.
- Implement atomic statistics.
- Implement character device and IOCTL.
- Implement sampling timer.
- Build, load and test the module.

### Day 2 — Backend and Demonstration

- Implement Python kernel client.
- Implement HTTP API.
- Build dashboard.
- Implement traffic generator.
- Integrate live updates.
- Test TCP, UDP and ICMP.
- Test module cleanup and reloading.
- Prepare screenshots and demonstration.

Do not add optional functionality until the complete core workflow works.

## 17. Definition of Done

The project is complete when:

1. A Windows or Linux host can start the VM using Vagrant.
2. The guest builds the custom Linux kernel module successfully.
3. The module registers actual Netfilter hooks.
4. Real IPv4 packets are counted inside the kernel.
5. Protocol-specific counters work.
6. Statistics are available through /dev/netstats.
7. The Python backend reads the real kernel statistics.
8. The dashboard displays live metrics.
9. TCP, UDP and ICMP traffic can be generated locally.
10. The dashboard reflects generated traffic.
11. Reset functionality works.
12. The module unloads cleanly.
13. The complete demonstration works without external internet access.

## 18. Coding Agent Instructions

Implement the project incrementally.

Before implementation:

- Inspect the available guest kernel headers.
- Verify the Netfilter API signatures.
- Verify that the kernel supports the required Netfilter functionality.
- Confirm the Vagrant box architecture.
- Create the project skeleton.

Then implement in this order:

1. Vagrant environment and provisioning.
2. Minimal kernel module and character device.
3. Netfilter hook registration.
4. Packet classification and counters.
5. IOCTL statistics interface.
6. Sampling timer and polling.
7. Python kernel client.
8. Backend API.
9. Dashboard.
10. Traffic generator.
11. Integration and cleanup tests.
12. Documentation.

Compile and test after each kernel implementation stage.

Never proceed by hiding kernel compilation errors or substituting user-space statistics.

When a kernel API differs from an example, adapt to the actual guest kernel headers.

Keep the implementation simple, maintainable and suitable for a two-day academic project.

Prioritize a working end-to-end demonstration over optional features.
