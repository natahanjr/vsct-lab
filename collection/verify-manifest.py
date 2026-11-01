#!/usr/bin/env python3
"""Verify the A6 analysis-code freeze manifest.

Analysis files are hashed directly. Raw-archive entries are verified by the
content hash recorded inside the archive's manifest.json, because the
manifest's own ``pulled_at`` field is mutable and must not be trusted.

Usage: python3 collection/verify-manifest.py
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, "docs/analysis-code.sha256")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    if not os.path.exists(MANIFEST):
        print(f"missing manifest: {MANIFEST}", file=sys.stderr)
        return 2

    code_ok = code_bad = raw_ok = raw_bad = 0
    problems: list[str] = []

    with open(MANIFEST) as f:
        for lineno, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            try:
                want, rel = line.split("  ", 1)
            except ValueError:
                problems.append(f"line {lineno}: malformed manifest line")
                continue
            path = os.path.join(ROOT, rel)

            if rel.startswith("data/raw/") and rel.endswith("/manifest.json"):
                if not os.path.exists(path):
                    raw_bad += 1
                    problems.append(f"missing raw manifest: {rel}")
                    continue
                with open(path) as mf:
                    meta = json.load(mf)
                archive = os.path.join(os.path.dirname(path), meta["file"])
                if not os.path.exists(archive):
                    raw_bad += 1
                    problems.append(f"missing raw archive: {archive}")
                    continue
                got = sha256_file(archive)
                if got == meta.get("sha256"):
                    raw_ok += 1
                else:
                    raw_bad += 1
                    problems.append(
                        f"raw hash mismatch: {archive} (got {got[:12]}…, "
                        f"manifest {str(meta.get('sha256'))[:12]}…)"
                    )
            else:
                if not os.path.exists(path):
                    code_bad += 1
                    problems.append(f"missing analysis file: {rel}")
                    continue
                got = sha256_file(path)
                if got == want:
                    code_ok += 1
                else:
                    code_bad += 1
                    problems.append(
                        f"analysis hash mismatch: {rel} (got {got[:12]}…, "
                        f"manifest {want[:12]}…)"
                    )

    print(f"analysis files: {code_ok} OK, {code_bad} mismatch")
    print(f"raw archives:   {raw_ok} OK, {raw_bad} mismatch")
    if problems:
        print("\nPROBLEMS:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("\nMANIFEST: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
