from collections import deque
import logging
import threading
import time
from typing import Any, Dict, List, Optional

try:
    from kernel_client import DeviceNotFoundError, KernelClient, KernelDeviceError
except ImportError:
    from backend.kernel_client import DeviceNotFoundError, KernelClient, KernelDeviceError

logger = logging.getLogger("netstats.api")


class StatsManager:
    """Manages kernel client communication, sampling history, and API responses."""

    def __init__(self, client: Optional[KernelClient] = None, max_history: int = 60) -> None:
        self.client = client or KernelClient()
        self.history: deque = deque(maxlen=max_history)
        self.lock = threading.Lock()
        self._running = False
        self._collector_thread: Optional[threading.Thread] = None
        self._start_time = time.time()

    def start_collector(self) -> None:
        """Start background collector to keep rolling history refreshed."""
        if self._running:
            return
        self._running = True
        self._collector_thread = threading.Thread(
            target=self._collector_loop, name="netstats-collector", daemon=True
        )
        self._collector_thread.start()

    def stop_collector(self) -> None:
        """Stop background collector cleanly."""
        self._running = False
        if self._collector_thread and self._collector_thread.is_alive():
            self._collector_thread.join(timeout=1.0)

    def _collector_loop(self) -> None:
        while self._running:
            try:
                if self.client.is_available():
                    stats = self.client.get_stats()
                    with self.lock:
                        # Append only if sequence changed or history is empty
                        if not self.history or self.history[-1]["sample_seq"] != stats["sample_seq"]:
                            self.history.append(stats)
            except Exception as e:
                logger.debug("Collector sample error: %s", e)
            time.sleep(0.5)

    def get_health(self) -> Dict[str, Any]:
        """Check status of backend and kernel module."""
        is_dev_present = self.client.is_available()
        driver_info = None
        error_msg = None

        if is_dev_present:
            try:
                driver_info = self.client.get_info()
            except Exception as e:
                error_msg = str(e)
        else:
            error_msg = "Device node /dev/netstats not found. Kernel module is likely not loaded."

        return {
            "status": "healthy" if is_dev_present and not error_msg else "degraded",
            "uptime_seconds": round(time.time() - self._start_time, 1),
            "device_available": is_dev_present,
            "driver_info": driver_info,
            "error": error_msg,
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get the latest statistics snapshot directly from kernel."""
        stats = self.client.get_stats()
        with self.lock:
            if not self.history or self.history[-1]["sample_seq"] != stats["sample_seq"]:
                self.history.append(stats)
        return stats

    def get_history(self) -> List[Dict[str, Any]]:
        """Return list of rolling history samples."""
        with self.lock:
            # If history is empty but device is available, grab one sample
            if not self.history and self.client.is_available():
                try:
                    self.history.append(self.client.get_stats())
                except Exception:
                    pass
            return list(self.history)

    def reset_stats(self) -> Dict[str, Any]:
        """Reset cumulative kernel statistics and clear local history."""
        self.client.reset_stats()
        with self.lock:
            self.history.clear()
        return {"status": "ok", "message": "Kernel statistics reset successfully"}

    def set_config(self, interval_ms: int) -> Dict[str, Any]:
        """Update sampling interval."""
        self.client.set_interval(interval_ms)
        return {
            "status": "ok",
            "message": f"Sampling interval updated to {interval_ms} ms",
            "interval_ms": interval_ms,
        }
