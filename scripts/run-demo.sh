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
    echo "Module not loaded. Attempting to load..."
    "${SCRIPT_DIR}/load.sh"
fi

echo "==> [NetStats Demo] Generating sample traffic (TCP, UDP, ICMP)..."
python3 "${PROJECT_ROOT}/tools/traffic_gen.py" --protocol all --duration 10

echo "==> [NetStats Demo] Demo traffic run completed."
echo "Visit the dashboard at http://localhost:8080"
