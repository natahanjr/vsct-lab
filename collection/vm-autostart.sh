#!/usr/bin/env bash
# Boot-time insurance for the VSCT lab: make sure all four VMs are up after a
# host reboot, even if libvirtd's own autostart misses one.
#
# Why this exists: on 2026-10-20 the host rebooted at 19:18 EAT, the VMs stayed
# off (autostart flags were never set), and the 03:15 guard + 03:30 batch found
# dead endpoints ("No route to host"), wasting session #11.
#
# Installed in the user crontab as:
#   @reboot sleep 45; /home/haaraphel/vsct-lab/collection/vm-autostart.sh
set -u
cd "$(dirname "$0")/.." || exit 1
LOG="collection/logs/vm-autostart.log"
{
  echo "[$(date -u +%FT%TZ)] vm-autostart starting (uptime: $(uptime -p))"
  # Connect once so the libvirt daemon/socket is definitely up.
  virsh list --all >/dev/null 2>&1 || { echo "libvirt unreachable; giving up"; exit 0; }
  for vm in attack-runner ubuntu-ep-1 ubuntu-ep-2 win-ep-1; do
    state=$(virsh domstate "$vm" 2>/dev/null | head -1)
    if [ "$state" = "running" ]; then
      echo "$vm: already running"
    else
      echo -n "$vm: starting -> "
      virsh start "$vm" 2>&1
    fi
  done
  virsh list --all
} >>"$LOG" 2>&1
