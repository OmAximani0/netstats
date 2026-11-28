#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
MODULE_KO="${PROJECT_ROOT}/kernel/netstats.ko"

if [ ! -f "${MODULE_KO}" ]; then
    echo "ERROR: ${MODULE_KO} does not exist. Run './scripts/build.sh' first."
    exit 1
fi

if lsmod | grep -q "^netstats "; then
    echo "INFO: netstats module is already loaded."
else
    echo "==> [NetStats Load] Inserting netstats module..."
    sudo insmod "${MODULE_KO}"
fi

# Wait briefly for udev to create /dev/netstats
for i in {1..10}; do
    if [ -e "/dev/netstats" ]; then
        break
    fi
    sleep 0.2
done

if [ ! -e "/dev/netstats" ]; then
    echo "ERROR: /dev/netstats device node was not created."
    exit 1
fi

if getent group netstats >/dev/null 2>&1; then
    sudo chgrp netstats /dev/netstats 2>/dev/null || true
    sudo chmod 0660 /dev/netstats 2>/dev/null || true
fi

echo "==> [NetStats Load] netstats module loaded successfully. Device node ready at /dev/netstats:"
ls -l /dev/netstats
