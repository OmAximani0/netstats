#!/usr/bin/env bash
set -euo pipefail

echo "==> [NetStats Unload] Stopping backend server if running..."
pkill -f "backend/server.py" || true

echo "==> [NetStats Unload] Checking if netstats module is loaded..."
if lsmod | grep -q "^netstats "; then
    echo "==> [NetStats Unload] Removing netstats module..."
    sudo rmmod netstats
    echo "==> [NetStats Unload] Module unloaded."
else
    echo "INFO: netstats module is not loaded."
fi

if [ -e "/dev/netstats" ]; then
    echo "WARNING: /dev/netstats still exists after module removal!"
    exit 1
else
    echo "==> [NetStats Unload] /dev/netstats removed cleanly."
fi
