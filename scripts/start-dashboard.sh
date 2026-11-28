#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

# Activate virtualenv if present
if [ -d "${PROJECT_ROOT}/.venv" ]; then
    source "${PROJECT_ROOT}/.venv/bin/activate"
fi

if [ ! -e "/dev/netstats" ]; then
    echo "WARNING: /dev/netstats does not exist. Ensure the kernel module is loaded with ./scripts/load.sh"
fi

echo "==> [NetStats Dashboard] Starting Python backend server on 0.0.0.0:8080..."
exec python3 "${PROJECT_ROOT}/backend/server.py"
