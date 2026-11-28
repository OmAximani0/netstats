#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

# Activate virtualenv if present
if [ -d "${PROJECT_ROOT}/.venv" ]; then
    source "${PROJECT_ROOT}/.venv/bin/activate"
fi

echo "==> [NetStats Demo] Verifying kernel module status..."
if ! lsmod | grep -q "^netstats "; then
    echo "Module not loaded. Building and loading..."
    "${SCRIPT_DIR}/build.sh"
    "${SCRIPT_DIR}/load.sh"
fi

echo "==> [NetStats Demo] Ensuring backend server is active..."
if ! pgrep -f "backend/server.py" >/dev/null 2>&1; then
    echo "Starting dashboard backend server in background on port 8080..."
    nohup python3 "${PROJECT_ROOT}/backend/server.py" > /tmp/netstats_backend.log 2>&1 &
    sleep 1
fi

echo "==> [NetStats Demo] Resetting statistics for clean demonstration..."
"${PROJECT_ROOT}/tools/netstats_cli" --reset

echo "==> [NetStats Demo] Generating mixed loopback traffic (TCP, UDP, ICMP) for 15s..."
python3 "${PROJECT_ROOT}/tools/traffic_gen.py" --protocol all --duration 15

echo ""
echo "==> [NetStats Demo] Statistics snapshot:"
"${PROJECT_ROOT}/tools/netstats_cli" --stats

echo ""
echo "======================================================="
echo " NetStats Demo run completed successfully!"
echo " Web Dashboard:  http://localhost:8080"
echo " Backend logs:   /tmp/netstats_backend.log"
echo " Status check:   ./scripts/status.sh"
echo "======================================================="
