#!/usr/bin/env bash
# VSCT Lab — 3-regime calibration driver (run ON an endpoint VM).
# Runs low/medium/high presets back-to-back with 20 s gaps, 5 minutes each,
# and records the exact UTC windows in cal-windows.txt for archive measurement.
cd "$HOME"

echo "cal-driver start: $(date -u +%Y-%m-%dT%H:%M:%SZ)" > cal-windows.txt

for r in low medium high; do
  T0=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  python3 "$HOME/loadgen.py" --regime "$r" --duration 300 --out "$HOME/cal-${r}-5min.csv" >> cal-driver.log 2>&1
  sleep 10
  T1=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  sleep 10
  echo "$r $T0 $T1" >> cal-windows.txt
done

echo "DONE $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> cal-windows.txt
