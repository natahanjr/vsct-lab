#!/usr/bin/env bash
# VSCT Lab — post-provisioning recalibration series (run ON an endpoint).
# Endpoints now have the auditd execve rules (vsct_exec) and the planted M3
# artifacts; loadgen now supports --sudo-share. Four 5-minute bursts,
# exact UTC windows recorded in cal2-windows.txt.
cd "$HOME"

echo "cal2 start: $(date -u +%Y-%m-%dT%H:%M:%SZ)" > cal2-windows.txt

run() {  # run <name> <loadgen args...>
  local name="$1"; shift
  local T0 T1
  T0=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  python3 "$HOME/loadgen.py" --duration 300 --out "$HOME/cal2-${name}.csv" "$@" >> cal2-driver.log 2>&1
  sleep 10
  T1=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  sleep 10
  echo "$name $T0 $T1" >> cal2-windows.txt
}

run low-base --rate 0.5
run low-v2   --rate 0.35 --sudo-share 0.0
run medium-base --rate 10
run high-base   --rate 60

echo "DONE $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> cal2-windows.txt
