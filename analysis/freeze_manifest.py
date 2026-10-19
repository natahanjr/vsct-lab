"""A6 freeze manifest — hash the analysis code + the frozen choices.

Run ONCE at the code freeze (after the A5 full-corpus runs, before session
#31) to produce docs/analysis-code.sha256: sha256 for every analysis code
file, the frozen vocabulary, requirements, the A5 run reports + their score
exports, and (optionally) the raw-pull manifests. The frozen
calibration-slice session ids and the learner params are recorded as
comments, so the test-week runs can be pinned to the exact frozen inputs.

Integrity: each report's embedded scores_file.sha256 is verified against the
actual file before it is recorded (mismatch aborts).

    ~/.venvs/vsct-analysis/bin/python analysis/freeze_manifest.py \
        --reports analysis/out/C1-w12.report.json ... \
        --calib-ids <id,id,...> \
        --raw \
        --out docs/analysis-code.sha256

Verify any time from the repo root:

    grep -v '^#' docs/analysis-code.sha256 | sha256sum -c -
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reports", nargs="+", required=True,
                    help="A5 condition reports (one per condition)")
    ap.add_argument("--calib-ids", required=True,
                    help="frozen calibration session ids (comma list, from "
                         "analysis/calib_check.py)")
    ap.add_argument("--test-ids", default="",
                    help="optional: test-week session ids (recorded when known)")
    ap.add_argument("--vocab", default=os.path.join(HERE, "out",
                                                    "features.vocab.json"))
    ap.add_argument("--raw", action="store_true",
                    help="also hash data/raw/*/manifest.json")
    ap.add_argument("--note", default="",
                    help="optional free-form note recorded in the header")
    ap.add_argument("--out", default=os.path.join(ROOT, "docs",
                                                  "analysis-code.sha256"))
    args = ap.parse_args()

    reports = []
    for p in args.reports:
        with open(p) as f:
            reports.append((os.path.abspath(p), json.load(f)))

    keys = ("calib_rule", "test_rule", "tau", "n_min", "days")
    base_cfg = reports[0][1]["config"]
    for p, r in reports:
        c = r["config"]
        for k in keys:
            if c.get(k) != base_cfg.get(k):
                sys.exit(f"freeze config mismatch on {k!r}:\n  {p}: "
                         f"{c.get(k)!r}\n  {args.reports[0]}: "
                         f"{base_cfg.get(k)!r}")
    conds = [r["condition"] for _, r in reports]
    if len(set(conds)) != len(conds):
        sys.exit(f"duplicate conditions in --reports: {conds}")

    calib_first = None
    for p, r in reports:
        sp = r.get("splits") or {}
        n_test = len((sp.get("test") or {}).get("sessions") or [])
        if n_test:
            sys.exit(f"{p} has a non-empty test split ({n_test} sessions) -- "
                     f"freeze reports must be test-free (test_rule=none)")
        got = set((sp.get("calib") or {}).get("sessions") or [])
        if calib_first is None:
            calib_first = got
        elif got != calib_first:
            sys.exit(f"reports disagree on their calibration sessions: {p}")
    want = {x.strip() for x in args.calib_ids.split(",") if x.strip()}
    if want != (calib_first or set()):
        sys.exit("--calib-ids does not match the reports' calibration "
                 "sessions:\n  only in --calib-ids: "
                 f"{sorted(want - (calib_first or set()))}\n  only in reports"
                 f"    : {sorted((calib_first or set()) - want)}")

    files = sorted(glob.glob(os.path.join(HERE, "*.py")))
    files.append(os.path.join(HERE, "requirements.txt"))
    files.append(os.path.abspath(args.vocab))
    for p, r in reports:
        files.append(p)
        sf = (r.get("scores_file") or {}).get("file")
        if not sf:
            continue
        sp = os.path.join(ROOT, sf)
        want = r["scores_file"]["sha256"]
        got = sha256_file(sp)
        if got != want:
            sys.exit(f"score export hash mismatch ({sf}):\n"
                     f"  report: {want}\n  actual: {got}")
        files.append(sp)
    if args.raw:
        files.extend(sorted(glob.glob(
            os.path.join(ROOT, "data", "raw", "*", "manifest.json"))))

    lines = [
        "# VSCT analysis -- A6 freeze manifest",
        f"# generated: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}",
        f"# conditions: {', '.join(conds)}",
        f"# calib rule (as executed at A5): {base_cfg.get('calib_rule')}",
        f"# frozen calibration session ids: {args.calib_ids}",
    ]
    if args.test_ids:
        lines.append(f"# test-week session ids: {args.test_ids}")
    lines += [
        f"# test rule (as executed at A5): {base_cfg.get('test_rule')}",
        f"# tau_FP: {base_cfg.get('tau')} | n_min: {base_cfg.get('n_min')}",
        f"# corpus days: {','.join(base_cfg.get('days') or [])}",
        "# learner params per condition:",
    ]
    for _, r in reports:
        lines.append(f"#   {r['condition']}: "
                     f"{json.dumps(r['config'].get('params'), sort_keys=True)}")
    lines.append("# pre-registration: docs/pre-registration.md + "
                 "docs/pre-registration.sha256 (v1.0 hash + §10 chain)")
    if args.note:
        lines.append(f"# note: {args.note}")
    lines.append("#")
    for path in files:
        rel = os.path.relpath(path, ROOT)
        lines.append(f"{sha256_file(path)}  {rel}")

    tmp = args.out + ".tmp"
    with open(tmp, "w") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp, args.out)

    out_show = (os.path.relpath(args.out, ROOT)
                if os.path.abspath(args.out).startswith(ROOT + os.sep)
                else args.out)
    print(f"wrote {out_show} -- {len(files)} files hashed")
    print(f"verify: grep -v '^#' {out_show} | sha256sum -c -")
    return 0


if __name__ == "__main__":
    sys.exit(main())
