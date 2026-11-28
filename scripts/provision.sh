#!/usr/bin/env bash
set -euo pipefail

echo "==> [NetStats Provisioning] Updating package indices..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -y

echo "==> [NetStats Provisioning] Installing core build tools and dependencies..."
apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    make \
    python3 \
    python3-venv \
    curl \
    iproute2 \
    iputils-ping

KERNEL_RELEASE="$(uname -r)"
echo "==> [NetStats Provisioning] Detected kernel: ${KERNEL_RELEASE}"

echo "==> [NetStats Provisioning] Ensuring matching kernel headers are installed..."
apt-get install -y --no-install-recommends "linux-headers-${KERNEL_RELEASE}" || {
    echo "WARNING: Direct package linux-headers-${KERNEL_RELEASE} was not found directly in apt."
    echo "Attempting to install generic linux-headers..."
    apt-get install -y --no-install-recommends linux-headers-generic
}

# Verify /lib/modules/$(uname -r)/build
BUILD_DIR="/lib/modules/${KERNEL_RELEASE}/build"
if [ ! -d "${BUILD_DIR}" ]; then
    echo "ERROR: Kernel build directory ${BUILD_DIR} does not exist!"
    echo "If a newer kernel was just installed, please reboot the VM with:"
    echo "    vagrant reload"
    echo "and re-run provision."
    exit 1
else
    echo "==> [NetStats Provisioning] Verified kernel build headers at ${BUILD_DIR}"
fi

# Configure device access group and udev rule
echo "==> [NetStats Provisioning] Configuring netstats device permissions and udev rule..."
if ! getent group netstats >/dev/null; then
    groupadd -r netstats
fi

if id -u vagrant >/dev/null 2>&1; then
    usermod -aG netstats vagrant
fi

# udev rule for /dev/netstats
cat <<'EOF' > /etc/udev/rules.d/99-netstats.rules
KERNEL=="netstats", GROUP="netstats", MODE="0660"
EOF

udevadm control --reload-rules || true
udevadm trigger || true

echo "==> [NetStats Provisioning] Completed successfully."
