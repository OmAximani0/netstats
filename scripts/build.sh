#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "==> [NetStats Build] Checking kernel build environment..."
KERNEL_RELEASE="$(uname -r)"
BUILD_DIR="/lib/modules/${KERNEL_RELEASE}/build"

if [ ! -d "${BUILD_DIR}" ]; then
    echo "ERROR: Kernel build tree not found at ${BUILD_DIR}"
    echo "Make sure linux-headers-${KERNEL_RELEASE} is installed."
    exit 1
fi

echo "==> [NetStats Build] Building kernel module..."
if [ -f "${PROJECT_ROOT}/kernel/Makefile" ]; then
    make -C "${PROJECT_ROOT}/kernel"
else
    echo "INFO: kernel/Makefile not yet present or module implementation pending."
fi

echo "==> [NetStats Build] Building userspace tools..."
if [ -f "${PROJECT_ROOT}/tools/netstats_cli.c" ]; then
    gcc -O2 -Wall -Wextra "${PROJECT_ROOT}/tools/netstats_cli.c" \
        -I "${PROJECT_ROOT}/include" \
        -o "${PROJECT_ROOT}/tools/netstats_cli"
    echo "==> [NetStats Build] tools/netstats_cli built successfully."
fi

echo "==> [NetStats Build] Build completed."
