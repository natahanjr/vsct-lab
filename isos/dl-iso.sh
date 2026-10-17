#!/usr/bin/env bash
# VSCT Lab — resumable Windows ISO downloader (retry loop; resumes from current size).
FILE="/home/haaraphel/vsct-lab/isos/Win11_Enterprise_Eval_26H2_EN-US_x64.iso"
URL="https://software-static.download.prss.microsoft.com/dbazure/26300.9457.260913-1737.26h2_ge_release_svc_refresh_CLIENTENTERPRISEEVAL_OEMRET_x64FRE_en-us.iso"

for i in $(seq 1 96); do
  curl -sS -L -C - --retry 5 --retry-delay 10 -o "$FILE" "$URL"
  rc=$?
  if [ $rc -eq 0 ]; then
    echo "DOWNLOAD COMPLETE $(date -u +%Y-%m-%dT%H:%M:%SZ)"
    exit 0
  fi
  echo "attempt $i failed rc=$rc at $(date -u +%Y-%m-%dT%H:%M:%SZ) — resuming in 30 s"
  sleep 30
done
echo "GAVE UP after 96 attempts"
exit 1
