#!/usr/bin/env bash
# VSCT Lab — capture a PNG screenshot of win-ep-1's console (progress checks).
# Usage: bash vms/screenshot-win.sh [/tmp/opencode/win-ep-1.png]
set -euo pipefail
OUT="${1:-/tmp/opencode/win-ep-1.png}"
RAW="/tmp/opencode/win-ep-1.ppm"
mkdir -p /tmp/opencode
sg libvirt -c "virsh -c qemu:///system screenshot win-ep-1 $RAW" >/dev/null
python3 - "$RAW" "$OUT" <<'PY'
import sys
from PIL import Image
Image.open(sys.argv[1]).save(sys.argv[2])
print(f"saved {sys.argv[2]}")
PY
