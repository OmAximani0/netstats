import errno
import fcntl
import os
import struct
from typing import Any, Dict, Optional


class KernelDeviceError(Exception):
    """Raised when an operation on /dev/netstats fails."""
    pass


class DeviceNotFoundError(KernelDeviceError):
    """Raised when /dev/netstats does not exist (module not loaded)."""
    pass


class KernelClient:
    """Interface to communicate with the NetStats kernel module via /dev/netstats."""

    DEVICE_PATH = "/dev/netstats"

    # Exact IOCTL commands defined by include/netstats_uapi.h
    IOC_GET_STATS = 0x80984E01
    IOC_RESET_STATS = 0x4E02
    IOC_SET_INTERVAL = 0x40044E03
    IOC_GET_INFO = 0x80204E04

    # Binary struct formats
    # struct netstats_snapshot (152 bytes)
    # version(u32), interval_ms(u32), timestamp_ns(u64), sample_seq(u64)
    # cumulative: 12 x u64
    # rates: 4 x u64
    SNAPSHOT_FORMAT = "=IIQQ12Q4Q"
    SNAPSHOT_SIZE = struct.calcsize(SNAPSHOT_FORMAT)

    # struct netstats_info (32 bytes)
    # abi_version(u32), min_interval_ms(u32), max_interval_ms(u32), cur_interval_ms(u32), driver_version(16s)
    INFO_FORMAT = "=IIII16s"
    INFO_SIZE = struct.calcsize(INFO_FORMAT)

    def __init__(self, device_path: str = DEVICE_PATH) -> None:
        self.device_path = device_path

    def is_available(self) -> bool:
        """Check if the character device node exists and can be opened."""
        return os.path.exists(self.device_path)

    def _open_device(self, read_only: bool = False) -> int:
        if not self.is_available():
            raise DeviceNotFoundError(
                f"Device '{self.device_path}' not found. Make sure the netstats kernel module is loaded."
            )
        flags = os.O_RDONLY if read_only else os.O_RDWR
        try:
            return os.open(self.device_path, flags)
        except OSError as e:
            raise KernelDeviceError(f"Failed to open '{self.device_path}': {e.strerror}") from e

    def get_info(self) -> Dict[str, Any]:
        """Fetch driver version and ABI info via NETSTATS_IOC_GET_INFO."""
        fd = self._open_device(read_only=True)
        try:
            buf = bytearray(self.INFO_SIZE)
            fcntl.ioctl(fd, self.IOC_GET_INFO, buf, True)
            abi_ver, min_int, max_int, cur_int, drv_ver = struct.unpack(self.INFO_FORMAT, buf)
            drv_ver_str = drv_ver.split(b"\x00", 1)[0].decode("utf-8", errors="replace")
            return {
                "driver_version": drv_ver_str,
                "abi_version": abi_ver,
                "min_interval_ms": min_int,
                "max_interval_ms": max_int,
                "cur_interval_ms": cur_int,
            }
        except OSError as e:
            raise KernelDeviceError(f"IOCTL GET_INFO failed: {e.strerror}") from e
        finally:
            os.close(fd)

    def get_stats(self) -> Dict[str, Any]:
        """Fetch real-time snapshot via NETSTATS_IOC_GET_STATS."""
        fd = self._open_device(read_only=True)
        try:
            buf = bytearray(self.SNAPSHOT_SIZE)
            fcntl.ioctl(fd, self.IOC_GET_STATS, buf, True)
            unpacked = struct.unpack(self.SNAPSHOT_FORMAT, buf)

            version = unpacked[0]
            interval_ms = unpacked[1]
            timestamp_ns = unpacked[2]
            sample_seq = unpacked[3]

            cumulative = {
                "rx_packets": unpacked[4],
                "tx_packets": unpacked[5],
                "rx_bytes": unpacked[6],
                "tx_bytes": unpacked[7],
                "tcp": {"packets": unpacked[8], "bytes": unpacked[9]},
                "udp": {"packets": unpacked[10], "bytes": unpacked[11]},
                "icmp": {"packets": unpacked[12], "bytes": unpacked[13]},
                "other": {"packets": unpacked[14], "bytes": unpacked[15]},
            }

            rates = {
                "rx_pps": unpacked[16],
                "tx_pps": unpacked[17],
                "rx_bps": unpacked[18],
                "tx_bps": unpacked[19],
                "rx_mbps": round((unpacked[18] * 8) / 1_000_000.0, 3),
                "tx_mbps": round((unpacked[19] * 8) / 1_000_000.0, 3),
            }

            return {
                "abi_version": version,
                "interval_ms": interval_ms,
                "timestamp_ns": timestamp_ns,
                "sample_seq": sample_seq,
                "cumulative": cumulative,
                "rates": rates,
            }
        except OSError as e:
            raise KernelDeviceError(f"IOCTL GET_STATS failed: {e.strerror}") from e
        finally:
            os.close(fd)

    def reset_stats(self) -> None:
        """Reset kernel cumulative counters via NETSTATS_IOC_RESET_STATS."""
        fd = self._open_device(read_only=False)
        try:
            fcntl.ioctl(fd, self.IOC_RESET_STATS)
        except OSError as e:
            raise KernelDeviceError(f"IOCTL RESET_STATS failed: {e.strerror}") from e
        finally:
            os.close(fd)

    def set_interval(self, interval_ms: int) -> None:
        """Update sampling interval in milliseconds via NETSTATS_IOC_SET_INTERVAL."""
        if not (250 <= interval_ms <= 5000):
            raise ValueError(f"Interval {interval_ms} ms is outside valid range (250 - 5000 ms)")

        fd = self._open_device(read_only=False)
        try:
            buf = struct.pack("=I", interval_ms)
            fcntl.ioctl(fd, self.IOC_SET_INTERVAL, buf)
        except OSError as e:
            raise KernelDeviceError(f"IOCTL SET_INTERVAL failed: {e.strerror}") from e
        finally:
            os.close(fd)
