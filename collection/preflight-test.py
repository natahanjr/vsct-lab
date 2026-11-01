#!/usr/bin/env python3
"""Preflight for the VSCT final test-week scoring.

Checks that exactly the nine Linux test sessions exist, each with 5 successful
executions, QC in stratum, feature files present, and malicious labels mapped
to every execution. Writes /tmp/opencode/test-ids.txt on 9/9 so the scoring
script can pin --test-rule without recomputing the list.
"""
from __future__ import annotations

import gzip
import json
import os
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LABELS = os.path.join(ROOT, "labels/collections.jsonl")
OUT = os.path.join(ROOT, "analysis/out")
TEST_IDS_FILE = "/tmp/opencode/test-ids.txt"

CALIB_IDS = [
    "20261021T173151-low-ep2-t1548_003",
    "20261021T174923-low-ep2-t1068",
    "20261022T173006-low-ep1-t1078",
    "20261023T173005-medium-ep2-t1548_003",
    "20261023T174737-medium-ep2-t1068",
    "20261024T214308-medium-ep1-t1078",
    "20261025T210059-high-ep2-t1548_003",
    "20261025T211834-high-ep2-t1068",
    "20261027T031214-high-ep1-t1078",
]

EXPECTED_ROWS = {
    "31": ("ubuntu-ep-2", "low", "t1548_003", 5),
    "32": ("ubuntu-ep-2", "low", "t1068", 5),
    "33": ("ubuntu-ep-1", "low", "t1078", 5),
    "35": ("ubuntu-ep-2", "medium", "t1548_003", 5),
    "36": ("ubuntu-ep-2", "medium", "t1068", 5),
    "37": ("ubuntu-ep-1", "medium", "t1078", 5),
    "39": ("ubuntu-ep-2", "high", "t1548_003", 5),
    "40": ("ubuntu-ep-2", "high", "t1068", 5),
    "41": ("ubuntu-ep-1", "high", "t1078", 5),
}


def load_labels() -> list[dict]:
    recs = []
    with open(LABELS) as f:
        for line in f:
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    return recs


def is_linux(r: dict) -> bool:
    ep = str(r.get("endpoint") or r.get("agent") or "").lower()
    return ep.startswith("ubuntu-") or ep.startswith("linux")


def main() -> int:
    recs = load_labels()
    by_id = {r["session_id"]: r for r in recs}
    errors: list[str] = []

    missing_calib = [s for s in CALIB_IDS if s not in by_id]
    if missing_calib:
        errors.append(f"missing calibration sessions: {missing_calib}")
    nonlinux_calib = [s for s in CALIB_IDS if s in by_id and not is_linux(by_id[s])]
    if nonlinux_calib:
        errors.append(f"non-Linux calibration sessions: {nonlinux_calib}")

    test = [
        r
        for r in recs
        if is_linux(r) and str(r.get("start_utc", ""))[:10] >= "2026-10-29"
    ]
    test.sort(key=lambda r: r.get("start_utc", ""))
    got = len(test)
    print(f"Linux test sessions found: {got}/9")
    for r in test:
        sid = r["session_id"]
        ex = r.get("executions", [])
        qc = r.get("qc", {}) or {}
        print(
            f"  {sid} | {r.get('regime')} {r.get('technique')} | "
            f"execs={len(ex)} rc_ok={all(e.get('rc') == 0 for e in ex)} | "
            f"qc_eps={qc.get('measured_eps')} stratum_ok={qc.get('stratum_ok')}"
        )

    cells = Counter(
        (r.get("regime"), r.get("technique"), len(r.get("executions", [])))
        for r in test
    )
    expected_cells = Counter(
        (reg, tech, k) for _, (_, reg, tech, k) in EXPECTED_ROWS.items()
    )
    if cells != expected_cells:
        errors.append(
            f"test cell coverage mismatch: got {dict(cells)} "
            f"expected {dict(expected_cells)}"
        )

    for r in test:
        sid = r["session_id"]
        ex = r.get("executions", [])
        if len(ex) != 5:
            errors.append(f"{sid}: {len(ex)} executions, expected 5")
        if not all(e.get("rc") == 0 for e in ex):
            errors.append(f"{sid}: non-zero execution rc")
        if not (r.get("qc", {}) or {}).get("stratum_ok"):
            errors.append(f"{sid}: qc.stratum_ok is not true")

    overlap = set(CALIB_IDS) & {r["session_id"] for r in test}
    if overlap:
        errors.append(f"calibration/test overlap: {sorted(overlap)}")

    days = sorted({str(r.get("start_utc", ""))[:10] for r in test})
    for d in days:
        p = os.path.join(OUT, f"features-{d}.ndjson.gz")
        if not os.path.exists(p):
            errors.append(f"missing feature file: {p}")

    sess_events: defaultdict[str, int] = defaultdict(int)
    sess_mal: defaultdict[str, int] = defaultdict(int)
    exec_mal: defaultdict[str, int] = defaultdict(int)
    exec_events: defaultdict[str, int] = defaultdict(int)
    for d in days:
        p = os.path.join(OUT, f"features-{d}.ndjson.gz")
        if not os.path.exists(p):
            continue
        with gzip.open(p, "rt") as f:
            for line in f:
                r = json.loads(line)
                sid = r.get("session_id")
                if not sid:
                    continue
                sess_events[sid] += 1
                if r.get("status") == "malicious":
                    sess_mal[sid] += 1
                for e in r.get("exec_ids") or []:
                    exec_events[e] += 1
                    if r.get("status") == "malicious":
                        exec_mal[e] += 1

    for r in test:
        sid = r["session_id"]
        if sess_events.get(sid, 0) == 0:
            errors.append(f"{sid}: no feature events")
        if sess_mal.get(sid, 0) == 0:
            errors.append(f"{sid}: no labelled malicious feature events")
        for e in r.get("executions", []):
            eid = e.get("exec_id")
            if exec_events.get(eid, 0) == 0:
                errors.append(f"{sid}/{eid}: no feature events")
            elif exec_mal.get(eid, 0) == 0:
                errors.append(f"{sid}/{eid}: no labelled malicious events")

    print(f"\nfeature days: {', '.join(days) if days else '(none)'}")
    print(
        "events per test session: "
        f"{ {s: sess_events.get(s, 0) for s in [r['session_id'] for r in test]} }"
    )
    print(
        "malicious per test session: "
        f"{ {s: sess_mal.get(s, 0) for s in [r['session_id'] for r in test]} }"
    )

    print("\n--calib-rule ids:" + ",".join(CALIB_IDS))
    if got == 9 and not errors:
        ids = ",".join(r["session_id"] for r in test)
        with open(TEST_IDS_FILE, "w") as f:
            f.write(ids + "\n")
        print("--test-rule ids:" + ids)
        print(f"\nwrote {TEST_IDS_FILE}")
    else:
        print(f"--test-rule ids:<{got}/9 sessions so far>")

    if errors:
        print("\nPREFLIGHT: FAIL")
        for e in errors:
            print("  -", e)
        return 1
    print("\nPREFLIGHT: PASS — ready to score (9 test sessions)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
