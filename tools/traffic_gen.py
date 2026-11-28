#!/usr/bin/env python3
"""
traffic_gen.py - Automated local loopback traffic generator for NetStats testing.
Generates TCP, UDP, and ICMP traffic entirely offline on 127.0.0.1.
"""

import argparse
import os
import socket
import subprocess
import sys
import threading
import time
from typing import Optional


def run_tcp_server(server_sock: socket.socket, stop_event: threading.Event) -> None:
    """Accept TCP connections and discard data until stopped."""
    server_sock.settimeout(0.5)
    while not stop_event.is_set():
        try:
            conn, _ = server_sock.accept()
            conn.settimeout(0.5)
            with conn:
                while not stop_event.is_set():
                    try:
                        data = conn.recv(65536)
                        if not data:
                            break
                    except socket.timeout:
                        continue
        except socket.timeout:
            continue
        except OSError:
            break


def run_tcp_workload(duration: float, rate_pps: int = 100, packet_size: int = 1024) -> None:
    """Generate TCP loopback traffic for a specified duration."""
    print(f"[*] Starting TCP generator: duration={duration}s, target_rate={rate_pps} pps, payload_size={packet_size}B")
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_sock.bind(("127.0.0.1", 0))
    server_sock.listen(5)
    server_port = server_sock.getsockname()[1]

    stop_event = threading.Event()
    server_thread = threading.Thread(target=run_tcp_server, args=(server_sock, stop_event), daemon=True)
    server_thread.start()

    time.sleep(0.1)

    payload = b"X" * packet_size
    delay = 1.0 / max(rate_pps, 1)
    packets_sent = 0
    bytes_sent = 0

    client_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client_sock.connect(("127.0.0.1", server_port))
        start_time = time.time()
        while time.time() - start_time < duration:
            client_sock.sendall(payload)
            packets_sent += 1
            bytes_sent += len(payload)
            if delay > 0:
                time.sleep(delay)
    except Exception as e:
        print(f"[!] TCP client error: {e}", file=sys.stderr)
    finally:
        client_sock.close()
        stop_event.set()
        server_sock.close()
        server_thread.join(timeout=1.0)

    elapsed = time.time() - start_time
    print(f"[+] TCP workload finished: {packets_sent} packets ({bytes_sent} bytes) in {elapsed:.2f}s ({packets_sent/elapsed:.1f} pps)")


def run_udp_receiver(recv_sock: socket.socket, stop_event: threading.Event) -> None:
    """Receive UDP datagrams and discard them until stopped."""
    recv_sock.settimeout(0.5)
    while not stop_event.is_set():
        try:
            recv_sock.recvfrom(65536)
        except socket.timeout:
            continue
        except OSError:
            break


def run_udp_workload(duration: float, rate_pps: int = 100, packet_size: int = 512) -> None:
    """Generate UDP loopback traffic for a specified duration."""
    print(f"[*] Starting UDP generator: duration={duration}s, target_rate={rate_pps} pps, payload_size={packet_size}B")
    recv_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    recv_sock.bind(("127.0.0.1", 0))
    recv_port = recv_sock.getsockname()[1]

    stop_event = threading.Event()
    recv_thread = threading.Thread(target=run_udp_receiver, args=(recv_sock, stop_event), daemon=True)
    recv_thread.start()

    time.sleep(0.1)

    send_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    payload = b"U" * packet_size
    delay = 1.0 / max(rate_pps, 1)
    packets_sent = 0
    bytes_sent = 0

    start_time = time.time()
    try:
        while time.time() - start_time < duration:
            send_sock.sendto(payload, ("127.0.0.1", recv_port))
            packets_sent += 1
            bytes_sent += len(payload)
            if delay > 0:
                time.sleep(delay)
    except Exception as e:
        print(f"[!] UDP client error: {e}", file=sys.stderr)
    finally:
        send_sock.close()
        stop_event.set()
        recv_sock.close()
        recv_thread.join(timeout=1.0)

    elapsed = time.time() - start_time
    print(f"[+] UDP workload finished: {packets_sent} datagrams ({bytes_sent} bytes) in {elapsed:.2f}s ({packets_sent/elapsed:.1f} pps)")


def run_icmp_workload(count: int = 20, duration: Optional[float] = None) -> None:
    """Generate ICMP ping traffic against 127.0.0.1."""
    if duration:
        # Calculate interval to fit count into duration
        count = max(int(duration * 4), 5)
        interval = max(duration / count, 0.1)
    else:
        interval = 0.2

    print(f"[*] Starting ICMP ping generator: count={count}, interval={interval:.2f}s against 127.0.0.1")
    cmd = ["ping", "-c", str(count), "-i", f"{interval:.2f}", "127.0.0.1"]

    start_time = time.time()
    try:
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if res.returncode != 0:
            print(f"[!] ping warning: {res.stderr.strip()}", file=sys.stderr)
    except FileNotFoundError:
        print("[!] 'ping' command not found on host/guest.", file=sys.stderr)
        return

    elapsed = time.time() - start_time
    print(f"[+] ICMP workload finished: {count} echo requests sent in {elapsed:.2f}s")


def run_all_workloads(duration: float, rate_pps: int = 80) -> None:
    """Run concurrent TCP, UDP, and ICMP workloads simultaneously."""
    print(f"=== Starting Mixed Traffic Workload (All Protocols) for {duration}s ===")
    threads = [
        threading.Thread(target=run_tcp_workload, args=(duration, rate_pps, 1024), name="traffic-tcp"),
        threading.Thread(target=run_udp_workload, args=(duration, rate_pps, 512), name="traffic-udp"),
        threading.Thread(target=run_icmp_workload, args=(int(duration * 2), duration), name="traffic-icmp"),
    ]

    for t in threads:
        t.start()

    for t in threads:
        t.join()

    print("=== Mixed Traffic Workload Completed ===")


def main() -> None:
    parser = argparse.ArgumentParser(description="NetStats Offline Traffic Generator")
    parser.add_argument(
        "--protocol",
        choices=["tcp", "udp", "icmp", "all"],
        default="all",
        help="Traffic protocol to generate (default: all)",
    )
    parser.add_argument(
        "--duration",
        type=float,
        default=10.0,
        help="Duration in seconds for TCP/UDP/All workloads (default: 10.0)",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=20,
        help="Packet count for ICMP ping workload (default: 20)",
    )
    parser.add_argument(
        "--rate",
        type=int,
        default=100,
        help="Target packets per second for TCP/UDP (default: 100)",
    )
    parser.add_argument(
        "--size",
        type=int,
        default=1024,
        help="Payload size in bytes for TCP/UDP (default: 1024)",
    )

    args = parser.parse_args()

    if args.protocol == "tcp":
        run_tcp_workload(duration=args.duration, rate_pps=args.rate, packet_size=args.size)
    elif args.protocol == "udp":
        run_udp_workload(duration=args.duration, rate_pps=args.rate, packet_size=args.size)
    elif args.protocol == "icmp":
        run_icmp_workload(count=args.count, duration=args.duration if args.duration != 10.0 else None)
    elif args.protocol == "all":
        run_all_workloads(duration=args.duration, rate_pps=args.rate)


if __name__ == "__main__":
    main()
