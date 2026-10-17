#!/usr/bin/env bash
# VSCT Lab — create and install the Windows endpoint (win-ep-1).
# Prereqs: isos/Win11_Enterprise_Eval_26H2_EN-US_x64.iso, vms/win-autounattend.xml,
#          vms/win-setup.ps1, libvirt default network.
# Run with libvirt access, e.g.:  sg libvirt -c 'bash 06-create-windows-vm.sh'
set -euo pipefail
cd "$(dirname "$0")"

ISO="/var/lib/libvirt/images/vsct/Win11_Enterprise_Eval_26H2_EN-US_x64.iso"
[ -f "$ISO" ] || ISO="isos/Win11_Enterprise_Eval_26H2_EN-US_x64.iso"
[ -f "$ISO" ] || { echo "missing $ISO" >&2; exit 1; }

# --- 1. build the unattend CD (volume label UNATTEND — see setup.ps1 lookup) --
rm -rf /tmp/vsct-unattend && mkdir -p /tmp/vsct-unattend
cp vms/win-autounattend.xml /tmp/vsct-unattend/autounattend.xml
cp vms/win-setup.ps1        /tmp/vsct-unattend/setup.ps1
genisoimage -quiet -J -R -V UNATTEND -o /tmp/vsct-unattend.iso /tmp/vsct-unattend
echo "unattend CD built: /tmp/vsct-unattend.iso"

# --- 2. create the VM ---------------------------------------------------------
if virsh -c qemu:///system dominfo win-ep-1 >/dev/null 2>&1; then
  echo "win-ep-1 already exists — nothing to do"
  exit 0
fi

mkdir -p images
virt-install --connect qemu:///system \
  --name win-ep-1 \
  --memory 4096 --vcpus 2 --cpu host \
  --machine q35 \
  --boot uefi,cdrom,hd \
  --disk path=/var/lib/libvirt/images/vsct/win-ep-1.qcow2,format=qcow2,bus=sata \
  --cdrom "$ISO" \
  --disk path=/tmp/vsct-unattend.iso,device=cdrom \
  --network network=default,model=e1000e,mac=52:54:00:aa:00:31 \
  --graphics vnc,listen=127.0.0.1,port=-1 \
  --video vga \
  --osinfo win11 \
  --noautoconsole

echo
echo "win-ep-1 created; unattended install should run (~20-30 min)."
echo "Monitor:  virsh -c qemu:///system screenshot win-ep-1 /tmp/opencode/win-1.ppm"
echo "Console:  virsh -c qemu:///system vncdisplay win-ep-1"
echo

# Unattend gate: the Windows media waits at "Press any key to boot from CD or
# DVD" — inject keypresses for ~30 s so setup boots without a human. (After the
# first reboot, do NOT send keys — setup must continue from the hard disk.)
echo "injecting boot keypresses (unattended CD boot gate)..."
for i in $(seq 1 15); do
  virsh -c qemu:///system send-key win-ep-1 KEY_SPACE 2>/dev/null || true
  sleep 2
done
# Some builds still surface the one interactive "Select location" screen; a
# single ENTER clicks the pre-selected partition:
#   virsh -c qemu:///system send-key win-ep-1 KEY_ENTER
