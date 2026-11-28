from http import HTTPStatus
from http.server import HTTPServer, SimpleHTTPRequestHandler
import json
import logging
import mimetypes
import os
import sys
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlparse

try:
    from api import StatsManager
    from kernel_client import DeviceNotFoundError, KernelClient, KernelDeviceError
except ImportError:
    from backend.api import StatsManager
    from backend.kernel_client import DeviceNotFoundError, KernelClient, KernelDeviceError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("netstats.server")

HOST = "0.0.0.0"
PORT = 8080


class NetStatsHandler(SimpleHTTPRequestHandler):
    """HTTP request handler serving REST API endpoints and dashboard assets."""

    stats_manager: StatsManager

    def __init__(self, *args, directory: Optional[str] = None, **kwargs) -> None:
        dashboard_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "dashboard"))
        super().__init__(*args, directory=dashboard_dir, **kwargs)

    def log_message(self, format: str, *args: Any) -> None:
        logger.debug("%s - %s", self.address_string(), format % args)

    def send_json_response(self, status: int, data: Any) -> None:
        payload = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.end_headers()
        self.wfile.write(payload)

    def send_json_error(self, status: int, error_msg: str, details: Optional[str] = None) -> None:
        payload: Dict[str, Any] = {"error": error_msg}
        if details:
            payload["details"] = details
        self.send_json_response(status, payload)

    def do_GET(self) -> None:
        parsed_url = urlparse(self.path)
        path = parsed_url.path

        if path == "/api/stats":
            try:
                data = self.stats_manager.get_stats()
                self.send_json_response(HTTPStatus.OK, data)
            except DeviceNotFoundError as e:
                self.send_json_error(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    "Kernel module not loaded or device node missing",
                    str(e),
                )
            except KernelDeviceError as e:
                self.send_json_error(HTTPStatus.INTERNAL_SERVER_ERROR, "Kernel IOCTL error", str(e))

        elif path == "/api/history":
            try:
                history = self.stats_manager.get_history()
                self.send_json_response(HTTPStatus.OK, history)
            except DeviceNotFoundError as e:
                self.send_json_error(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    "Kernel module not loaded or device node missing",
                    str(e),
                )
            except Exception as e:
                self.send_json_error(HTTPStatus.INTERNAL_SERVER_ERROR, "Failed to retrieve history", str(e))

        elif path == "/api/health":
            health = self.stats_manager.get_health()
            status_code = HTTPStatus.OK if health["status"] == "healthy" else HTTPStatus.SERVICE_UNAVAILABLE
            self.send_json_response(status_code, health)

        elif path == "/" or not path.startswith("/api/"):
            # Serve dashboard static files
            super().do_GET()

        else:
            self.send_json_error(HTTPStatus.NOT_FOUND, f"Endpoint '{path}' not found")

    def do_POST(self) -> None:
        parsed_url = urlparse(self.path)
        path = parsed_url.path

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length) if content_length > 0 else b""

        if path == "/api/reset":
            try:
                res = self.stats_manager.reset_stats()
                self.send_json_response(HTTPStatus.OK, res)
            except DeviceNotFoundError as e:
                self.send_json_error(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    "Cannot reset: Kernel module not loaded",
                    str(e),
                )
            except KernelDeviceError as e:
                self.send_json_error(HTTPStatus.INTERNAL_SERVER_ERROR, "Reset failed", str(e))

        elif path == "/api/config":
            try:
                req_data = json.loads(body.decode("utf-8")) if body else {}
                interval_ms = req_data.get("interval_ms")
                if interval_ms is None or not isinstance(interval_ms, int):
                    self.send_json_error(
                        HTTPStatus.BAD_REQUEST, "Missing or invalid integer 'interval_ms' (250-5000)"
                    )
                    return
                res = self.stats_manager.set_config(interval_ms)
                self.send_json_response(HTTPStatus.OK, res)
            except ValueError as e:
                self.send_json_error(HTTPStatus.BAD_REQUEST, str(e))
            except DeviceNotFoundError as e:
                self.send_json_error(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    "Cannot configure: Kernel module not loaded",
                    str(e),
                )
            except KernelDeviceError as e:
                self.send_json_error(HTTPStatus.INTERNAL_SERVER_ERROR, "Config update failed", str(e))

        else:
            self.send_json_error(HTTPStatus.NOT_FOUND, f"Endpoint '{path}' not found")


def run_server(host: str = HOST, port: int = PORT) -> None:
    client = KernelClient()
    stats_mgr = StatsManager(client=client)
    stats_mgr.start_collector()

    NetStatsHandler.stats_manager = stats_mgr

    server = HTTPServer((host, port), NetStatsHandler)
    logger.info("NetStats backend listening at http://%s:%d", host, port)
    logger.info("Serving dashboard from directory: %s", os.path.abspath("dashboard"))

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down backend server...")
    finally:
        stats_mgr.stop_collector()
        server.server_close()
        logger.info("Backend server stopped.")


if __name__ == "__main__":
    # Ensure current directory or parent is in python path
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(current_dir, ".."))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

    port = PORT
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass

    run_server(port=port)
