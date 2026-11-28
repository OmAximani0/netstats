#!/usr/bin/env bash
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "================ NetStats Status ================"
echo -n "Kernel release:         "
uname -r

echo -n "Module (netstats):      "
if lsmod | grep -q "^netstats "; then
    echo "LOADED"
else
    echo "NOT LOADED"
fi

echo -n "Device (/dev/netstats): "
if [ -e "/dev/netstats" ]; then
    echo "PRESENT"
    ls -l /dev/netstats
else
    echo "NOT FOUND"
fi

echo -n "Dashboard process:      "
if pgrep -f "backend/server.py" >/dev/null 2>&1; then
    echo "RUNNING (PID: $(pgrep -f "backend/server.py" | head -n 1))"
else
    echo "STOPPED"
fi

if [ -x "${PROJECT_ROOT}/tools/netstats_cli" ] && [ -e "/dev/netstats" ]; then
    echo ""
    echo "--- Current Snapshot ---"
    "${PROJECT_ROOT}/tools/netstats_cli" --summary || true
fi
echo "================================================="
