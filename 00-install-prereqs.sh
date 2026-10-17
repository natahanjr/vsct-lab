#!/usr/bin/env bash
# VSCT Lab — one-time prerequisite installer (Ubuntu 24.04 / Linux Mint 22.x)
# Usage:  sudo bash 00-install-prereqs.sh
set -euo pipefail

TARGET_USER="${SUDO_USER:-haaraphel}"

if [ "$(id -u)" -ne 0 ]; then
  echo "ERROR: run with sudo:  sudo bash 00-install-prereqs.sh"
  exit 1
fi

echo "[1/5] apt update ..."
apt-get update

echo "[2/5] installing virtualization + tooling packages ..."
DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=a apt-get install -y \
  qemu-system-x86 qemu-utils \
  libvirt-daemon-system libvirt-clients \
  virtinst virt-manager \
  cloud-image-utils \
  ovmf \
  python3-venv python3-pip \
  jq unzip tcpdump \
  docker.io docker-compose-v2

echo "[3/5] kernel setting for Wazuh indexer ..."
sysctl -w vm.max_map_count=262144
echo 'vm.max_map_count=262144' > /etc/sysctl.d/99-wazuh.conf

echo "[4/5] enabling services ..."
systemctl enable --now docker
systemctl enable --now libvirtd 2>/dev/null || {
  systemctl enable --now virtqemud.socket virtnetworkd.socket virtstoraged.socket virtnodedevd.socket 2>/dev/null || true
}
sleep 2
virsh net-start default 2>/dev/null || true
virsh net-autostart default 2>/dev/null || true

echo "[5/5] adding $TARGET_USER to docker, libvirt, kvm groups ..."
for g in docker libvirt kvm; do
  getent group "$g" >/dev/null || groupadd --system "$g"
done
usermod -aG docker,libvirt,kvm "$TARGET_USER"

echo
echo "DONE."
echo "IMPORTANT: log out and back in (or reboot) so the group changes apply."
echo "Quick checks afterwards:"
echo "  docker run --rm hello-world"
echo "  virsh list --all"
