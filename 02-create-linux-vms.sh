#!/usr/bin/env bash
# VSCT Lab — create the three Linux VMs from the Ubuntu 22.04 cloud image.
# Usage:  sudo bash 02-create-linux-vms.sh
# Requires: 00-install-prereqs.sh done; images/jammy-server-cloudimg-amd64.img present.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "ERROR: run with sudo:  sudo bash 02-create-linux-vms.sh"
  exit 1
fi

LAB_USER="${SUDO_USER:-haaraphel}"
USER_HOME="$(getent passwd "$LAB_USER" | cut -d: -f6)"
LAB="$USER_HOME/vsct-lab"
IMG="$LAB/images/jammy-server-cloudimg-amd64.img"
POOL="/var/lib/libvirt/images/vsct"
BASEIMG="$POOL/jammy-base.img"
SSH_KEY="$USER_HOME/.ssh/id_ed25519"
SSH_PUB="$(cat "$USER_HOME/.ssh/id_ed25519.pub")"

[ -f "$IMG" ] || { echo "ERROR: cloud image not found: $IMG (check the background download)"; exit 1; }
mkdir -p "$POOL"

if [ ! -f "$BASEIMG" ]; then
  echo "copying base cloud image into the libvirt pool (needed: QEMU cannot read your home dir) ..."
  cp "$IMG" "$BASEIMG"
fi

create_vm() {
  local name=$1 mac=$2 ip=$3 mem=$4 vcpus=$5
  if virsh dominfo "$name" >/dev/null 2>&1; then
    echo "VM $name already exists — skipping"
    return 0
  fi
  echo "--- creating $name ($ip) ---"

  cat > "$POOL/$name-user-data.yaml" <<EOF
#cloud-config
hostname: $name
manage_etc_hosts: true
ssh_authorized_keys:
  - $SSH_PUB
package_update: true
packages:
  - auditd
  - audispd-plugins
  - openssh-server
  - jq
  - curl
  - python3
runcmd:
  - [ systemctl, enable, --now, auditd ]
EOF
  cloud-localds "$POOL/$name-seed.iso" "$POOL/$name-user-data.yaml"

  if [ ! -f "$POOL/$name.qcow2" ]; then
    qemu-img create -q -f qcow2 -F qcow2 -b "$BASEIMG" "$POOL/$name.qcow2"
    qemu-img resize -q "$POOL/$name.qcow2" 20G
  fi

  # stable DHCP address on the default NAT network
  virsh net-update default add ip-dhcp-host \
    "<host mac='$mac' name='$name' ip='$ip'/>" --live --config >/dev/null 2>&1 || true

  virt-install --name "$name" --memory "$mem" --vcpus "$vcpus" \
    --cpu host-passthrough --import --os-variant ubuntu22.04 \
    --disk "$POOL/$name.qcow2",bus=virtio \
    --disk "$POOL/$name-seed.iso",device=cdrom \
    --network network=default,mac="$mac" \
    --graphics none --console pty,target_type=serial --noautoconsole >/dev/null

  echo "waiting for $name to accept SSH ..."
  for i in $(seq 1 60); do
    if ssh -i "$SSH_KEY" -o BatchMode=yes -o StrictHostKeyChecking=accept-new \
         -o UserKnownHostsFile=/dev/null -o ConnectTimeout=5 "ubuntu@$ip" true 2>/dev/null; then
      echo "$name is up at $ip"
      return 0
    fi
    sleep 10
  done
  echo "WARNING: $name did not answer SSH within 10 min — check: virsh console $name"
  return 1
}

create_vm ubuntu-ep-1    52:54:00:aa:00:11 192.168.122.11 2048 2
create_vm ubuntu-ep-2    52:54:00:aa:00:12 192.168.122.12 2048 2
create_vm attack-runner  52:54:00:aa:00:20 192.168.122.20 2048 2

echo
echo "VMs:"
virsh list --all
