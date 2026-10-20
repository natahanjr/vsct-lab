#!/usr/bin/env bash
# Boot-time insurance for the VSCT lab: make sure all four VMs are up after a
# host reboot, even if libvirtd's own autostart misses one.
#
# Why this exists: on 2026-10-20 the host rebooted at 19:18 EAT, the VMs stayed
# off (autostart flags were never set), and the 03:15 guard + 03:30 batch found
# dead endpoints ("No route to host"), wasting session #11.
#
# libvirtd's own autostart is the primary mechanism (flags set on all four
# domains). This script is the fallback: it waits for libvirtd to be ready and
# to have *defined* the domains (on the 2026-10-20 11:51 EAT reboot the daemon
# had not loaded the domain list yet 45 s after boot, so a start attempt there
# failed with "failed to get domain"), then starts anything still down.
#
# Installed in the user crontab as:
#   @reboot sleep 45; /home/haaraphel/vsct-lab/collection/vm-autostart.sh
set -u
cd "$(dirname "$0")/.." || exit 1
LOG="collection/logs/vm-autostart.log"
VMS="attack-runner ubuntu-ep-1 ubuntu-ep-2 win-ep-1"

{
  echo "[$(date -u +%FT%TZ)] vm-autostart starting (uptime: $(uptime -p))"

  # Wait up to 5 min for libvirt to answer AND to know the domains.
  ready=0
  for i in $(seq 1 30); do
    if virsh list --all >/dev/null 2>&1 && virsh dominfo attack-runner >/dev/null 2>&1; then
      ready=1
      echo "libvirt ready after ~$((i * 10))s"
      break
    fi
    sleep 10
  done
  if [ "$ready" != 1 ]; then
    echo "libvirt did not become ready within 5 min — aborting (libvirtd.service is enabled; check it)"
    exit 0
  fi

  # Start whatever is not running yet (idempotent: "already running" is a no-op).
  for vm in $VMS; do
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
