#!/usr/bin/env python3
"""VSCT analysis — Step 2: dataset builder (labels, strata, exclusions).

Reads the canonical events emitted by `parser.py` (Step 1) plus the
ground-truth labels and produces a **labeled event stream**: every event is
classified and annotated, but nothing is sampled yet (sampling rules live in
the corpus/feature stage).

Classification (priority order):

  1. ``pre_collection`` — ts before the first *included* session start
     (pre-registration §3: pre-M4 calibration / pre-approval smokes / pilot
     data are never in the confirmatory corpus).
  2. ``malicious``      — ts inside an execution window padded
     ``[t0 − 10 s, t1 + 30 s]`` (pre-registration §2; same geometry as
     ``collection/verify-day.py``) of an included, ``capture_verified``
     execution.
  3. ``excluded_session`` — ts inside the guarded window
     ``[start − 10 s, end + 180 s]`` of a session that is not part of the
     official collection (rehearsal, QC-fail, smoke) **or** that is listed in
     ``labels/exclusions.jsonl``. The +180 s guard covers
     the QC wait and indexing drain so excluded sessions cannot leak events
     into benign pools (`docs/collection-plan.md` §Exclusions).
  4. ``benign``         — everything else on a lab endpoint after the
     collection start.

Included session rule (`docs/collection-plan.md`, machine-checkable):
note starts with ``official collection`` **and** ``qc.stratum_ok == true``
**and** the note does not carry ``phase=rehearsal`` **and** the session id is
not listed in ``labels/exclusions.jsonl``. The exclusion file is the
canonical human-audit list and is authoritative for machine inclusion: rows
#9/#10 were QC-ok but had zero archived evidence and are excluded by id.
File entries with no collections record (e.g., the aborted row-11 attempt)
are reported as ``exclusions_file_no_record``; they cannot be dropped from a
stream that has no session record and are not audit failures.

Volume stratum per event: trailing 5-minute event rate of the event's own
endpoint, ``count(ts in (ts−300 s, ts]) / 300`` per pre-registration §2;
``low < 2``, ``moderate 2–50``, ``high ≥ 50``. Rates are seeded across day
boundaries from the previous day's tail (exact, deterministic).

Execution-label corrections: ``labels/fixups.jsonl`` is applied at load time
(field = new value, keyed by ``exec_id``) — raw label files stay untouched.

Stdlib only; deterministic output (gzip mtime=0, sorted keys); two streaming
passes per day (no full-corpus materialization).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import sys
from bisect import bisect_right
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "out")
LABELS = os.path.join(ROOT, "labels")

COLLECTIONS = os.path.join(LABELS, "collections.jsonl")
EXECUTIONS = os.path.join(LABELS, "executions.jsonl")
FIXUPS = os.path.join(LABELS, "fixups.jsonl")
EXCLUSIONS = os.path.join(LABELS, "exclusions.jsonl")

DATASET_VERSION = "step2-v2"

PAD_PRE_MS = 10_000          # execution window: t0 − 10 s
PAD_POST_MS = 30_000         # execution window: t1 + 30 s
SESS_PRE_MS = 10_000         # excluded session window: start − 10 s
SESS_POST_MS = 180_000       # excluded session window: end + 180 s (drain)
RATE_WIN_MS = 300_000        # trailing 5-minute rate
LOW_MAX = 2.0                # stratum: low < 2 eps
HIGH_MIN = 50.0              # stratum: high >= 50 eps

_AUDIT_TYPE = re.compile(r"type=(\w+)")
_AUDIT_PID = re.compile(r"pid=(\d+)")
_AUDIT_SES = re.compile(r"ses=(\d+)")
_BSM_TYPE = re.compile(r"audit\[\d+\]: (\w+)")
_WEEK = re.compile(r"\bW(\d+)\b")


# ---------------------------------------------------------------- utilities

def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_utc_ms(s):
    if not s:
        return None
    try:
        return int(
            datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() * 1000
        )
    except ValueError:
        return None


def iso_ms(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%S.%f"
    )[:-3] + "Z"


def load_jsonl(path: str) -> list[dict]:
    recs = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    return recs


def merged_intervals(pairs: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if not pairs:
        return []
    pairs = sorted(pairs)
    out = [list(pairs[0])]
    for s, e in pairs[1:]:
        if s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return [(s, e) for s, e in out]


class IntervalIndex:
    """Sorted merged intervals; contains() and overlap() via binary search."""

    def __init__(self, intervals: list[tuple[int, int]]):
        self.intervals = intervals
        self.starts = [s for s, _ in intervals]
        self.ends = [e for _, e in intervals]

    def contains(self, t: int) -> bool:
        i = bisect_right(self.starts, t) - 1
        return i >= 0 and t <= self.ends[i]

    def overlaps(self, a: int, b: int) -> list[tuple[int, int]]:
        return [(s, e) for s, e in self.intervals if s <= b and e >= a]


def audit_signature(decoder, location, full_log):
    """Returns (stream, sig): stream in {'auditd','journald',None}."""
    log = full_log or ""
    if decoder == "auditd" and location == "/var/log/audit/audit.log":
        t = _AUDIT_TYPE.search(log)
        p = _AUDIT_PID.search(log)
        s = _AUDIT_SES.search(log)
        return "auditd", (t.group(1) if t else None, p.group(1) if p else None,
                          s.group(1) if s else None)
    if decoder == "solaris_bsm" and location == "journald":
        t = _BSM_TYPE.search(log)
        p = _AUDIT_PID.search(log)
        s = _AUDIT_SES.search(log)
        return "journald", (t.group(1) if t else None, p.group(1) if p else None,
                            s.group(1) if s else None)
    return None, None


# ------------------------------------------------------------------- labels

def load_exclusions() -> list[dict]:
    """Canonical human-audit exclusion list (required Step-2 input)."""
    if not os.path.exists(EXCLUSIONS):
        raise SystemExit(f"missing canonical exclusions file: {EXCLUSIONS}")
    return load_jsonl(EXCLUSIONS)


def load_sessions(exclusion_ids: set[str] | None = None):
    """Returns (by_id, included, excluded_summary).

    ``exclusion_ids`` is loaded from the canonical exclusions file when not
    supplied, so every call site (dataset, baseline, calib_check) gets the
    same machine-enforced inclusion rule.
    """
    if exclusion_ids is None:
        exclusion_ids = {r.get("session_id") for r in load_exclusions()
                         if r.get("session_id")}
    by_id: dict[str, dict] = {}
    included: list[dict] = []
    excluded: list[dict] = []
    for r in load_jsonl(COLLECTIONS):
        sid = r.get("session_id")
        note = r.get("note") or ""
        ok = (r.get("qc") or {}).get("stratum_ok") is True
        is_official = note.startswith("official collection")
        is_rehearsal = "phase=rehearsal" in note
        is_listed = sid in exclusion_ids
        inc = is_official and ok and not is_rehearsal and not is_listed
        r["_included"] = inc
        r["_start_ms"] = parse_utc_ms(r.get("start_utc"))
        r["_end_ms"] = parse_utc_ms(r.get("end_utc"))
        m = _WEEK.search(note)
        r["_week"] = int(m.group(1)) if m else None
        by_id[sid] = r
        if inc:
            included.append(r)
        else:
            if is_rehearsal:
                reason = "rehearsal"
            elif not is_official:
                reason = "not_official"
            elif not ok:
                reason = "qc_fail"
            else:
                reason = "exclusions_file"
            excluded.append({"session_id": sid, "reason": reason, "note": note})
    included.sort(key=lambda r: r["_start_ms"] or 0)
    return by_id, included, excluded


def load_executions(sessions_by_id):
    """Applies fixups; maps executions to sessions. -> (execs, included_execs, audits)"""
    fixups = load_jsonl(FIXUPS) if os.path.exists(FIXUPS) else []
    by_exec: dict[str, dict] = {}
    for f in fixups:
        by_exec.setdefault(f["exec_id"], {})[f["field"]] = f["new"]

    execs: dict[str, dict] = {}
    for r in load_jsonl(EXECUTIONS):
        for field, new in by_exec.get(r["exec_id"], {}).items():
            r[field] = new
        execs[r["exec_id"]] = r

    exec_session: dict[str, str] = {}
    for sid, s in sessions_by_id.items():
        for e in s.get("executions") or []:
            exec_session[e["exec_id"]] = sid

    included_execs: list[dict] = []
    unverified_included: list[str] = []
    for eid, e in execs.items():
        sid = exec_session.get(eid)
        if sid is None:
            continue
        s = sessions_by_id[sid]
        if not s["_included"]:
            continue
        if e.get("capture_verified") is True:
            e["_session_id"] = sid
            e["_week"] = s["_week"]
            included_execs.append(e)
        else:
            unverified_included.append(eid)
    included_execs.sort(key=lambda e: e["start_utc"] or "")
    audits = {
        "fixups_applied": len(by_exec),
        "fixups_unapplied": sum(1 for eid in by_exec if eid not in execs),
        "unverified_included_execs": sorted(unverified_included),
    }
    return execs, included_execs, audits


# ------------------------------------------------------------------- build

def build_day(day, included, execs, seed, official_start_ms, excluded_idx):
    in_path = os.path.join(OUT, f"events-{day}.ndjson.gz")
    out_path = os.path.join(OUT, f"dataset-{day}.ndjson.gz")

    # execution window entries per endpoint
    win_by_agent: dict[str, list[tuple[int, int, str, str, str | None, int | None]]] = {}
    for e in execs:
        t0 = parse_utc_ms(e.get("start_utc"))
        t1 = parse_utc_ms(e.get("end_utc"))
        if t0 is None or t1 is None:
            continue
        win_by_agent.setdefault(e["host"], []).append(
            (t0 - PAD_PRE_MS, t1 + PAD_POST_MS, e["exec_id"],
             e["technique"], e.get("_session_id"), e.get("_week"))
        )

    # included session spans per endpoint (for benign attribution)
    spans_by_agent: dict[str, list[tuple[int, int, str, int | None]]] = {}
    for s in included:
        if s["_start_ms"] is not None and s["_end_ms"] is not None:
            spans_by_agent.setdefault(s["endpoint"], []).append(
                (s["_start_ms"], s["_end_ms"], s["session_id"], s["_week"])
            )
    for h in spans_by_agent:
        spans_by_agent[h].sort()

    # -- pass 1: minimal arrays + audit signature sets
    agents: list[str] = []
    tss: list[int | None] = []
    streams: list[str | None] = []
    sigs: list[tuple | None] = []
    set_a: set[tuple] = set()
    set_j: set[tuple] = set()
    with gzip.open(in_path, "rt", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            agents.append(r["agent"])
            tss.append(r.get("ts_epoch_ms"))
            st, sig = audit_signature(r.get("decoder"), r.get("location"),
                                      r.get("full_log"))
            streams.append(st)
            sigs.append(sig)
            if sig and all(x is not None for x in sig):
                if st == "auditd":
                    set_a.add(sig)
                elif st == "journald":
                    set_j.add(sig)

    # -- rates: per agent combined (seed + day) two-pointer
    n = len(agents)
    eps: list[float | None] = [None] * n
    by_agent: dict[str, list[int]] = {}
    for i, a in enumerate(agents):
        if tss[i] is not None:
            by_agent.setdefault(a, []).append(i)
    for a, idxs in by_agent.items():
        combined = [(tss[i], i) for i in idxs] + [(s, -1) for s in seed.get(a, [])]
        combined.sort(key=lambda x: (x[0], x[1]))  # ascending; seeds (-1) first
        ts_arr = [c[0] for c in combined]
        lo = 0
        for pos, (t, seq) in enumerate(combined):
            while ts_arr[lo] <= t - RATE_WIN_MS:
                lo += 1
            if seq >= 0:
                hi = bisect_right(ts_arr, t)  # count all ties at this ts
                eps[seq] = (hi - lo) / 300.0

    def stratum(e):
        if e is None:
            return None
        return "low" if e < LOW_MAX else "high" if e >= HIGH_MIN else "moderate"

    # -- pass 2: classify, annotate, write
    counts = {"malicious": 0, "benign": 0, "excluded_session": 0,
              "pre_collection": 0, "no_ts": 0}
    by_status_agent: dict[str, dict[str, int]] = {}
    by_status_stratum: dict[str, dict[str, int]] = {}
    mal_by_technique: dict[str, int] = {}
    events_per_exec_day: dict[str, int] = {}
    mal_in_excluded = 0
    dual = 0
    i = -1
    tmp = out_path + ".tmp"
    with gzip.open(in_path, "rt", encoding="utf-8") as f, open(tmp, "wb") as raw_out:
        with gzip.GzipFile(fileobj=raw_out, mode="wb", compresslevel=6, mtime=0) as gz:
            for line in f:
                i += 1
                r = json.loads(line)
                t = tss[i]
                agent = r["agent"]
                exec_ids: list[str] = []
                techniques: list[str] = []
                session_id, week = None, None
                if t is None:
                    status = "no_ts"
                elif t < official_start_ms:
                    status = "pre_collection"
                else:
                    hit_exec = False
                    for w0, w1, eid, tech, sid, wk in win_by_agent.get(agent, []):
                        if w0 <= t <= w1:
                            hit_exec = True
                            exec_ids.append(eid)
                            if tech not in techniques:
                                techniques.append(tech)
                            if session_id is None:
                                session_id, week = sid, wk
                    if hit_exec:
                        status = "malicious"
                        if excluded_idx.get(agent) and excluded_idx[agent].contains(t):
                            mal_in_excluded += 1
                    elif excluded_idx.get(agent) and excluded_idx[agent].contains(t):
                        status = "excluded_session"
                    else:
                        status = "benign"
                        for s0, s1, sid, wk in spans_by_agent.get(agent, []):
                            if s0 <= t <= s1:
                                session_id, week = sid, wk
                                break

                counts[status] += 1
                by_status_agent.setdefault(status, {})
                by_status_agent[status][agent] = by_status_agent[status].get(agent, 0) + 1
                st = stratum(eps[i])
                if st:
                    by_status_stratum.setdefault(status, {})
                    by_status_stratum[status][st] = by_status_stratum[status].get(st, 0) + 1
                if status == "malicious":
                    for eid in exec_ids:
                        events_per_exec_day[eid] = events_per_exec_day.get(eid, 0) + 1
                    for tech in techniques:
                        mal_by_technique[tech] = mal_by_technique.get(tech, 0) + 1

                is_dual = False
                if sigs[i] and all(x is not None for x in sigs[i]):
                    is_dual = (sigs[i] in set_a) and (sigs[i] in set_j)
                    dual += 1 if is_dual else 0

                r2 = dict(r)
                r2.update({
                    "status": status,
                    "stratum": st,
                    "eps_5m": round(eps[i], 3) if eps[i] is not None else None,
                    "exec_ids": exec_ids,
                    "techniques": techniques,
                    "session_id": session_id,
                    "week": week,
                    "dual_audit": is_dual,
                })
                gz.write(json.dumps(r2, sort_keys=True,
                                    separators=(",", ":")).encode() + b"\n")
    os.replace(tmp, out_path)

    if sum(counts.values()) != n:
        raise SystemExit(f"counts {sum(counts.values())} != events {n} for {day}")

    # tail seed for the next day (per-agent, last 5 minutes of this day)
    tail: dict[str, list[int]] = {}
    max_ts: dict[str, int] = {}
    for a, t in zip(agents, tss):
        if t is not None and t > max_ts.get(a, -1):
            max_ts[a] = t
    for a, t in zip(agents, tss):
        if t is not None and t > max_ts[a] - RATE_WIN_MS:
            tail.setdefault(a, []).append(t)
    for a in tail:
        tail[a].sort()

    report = {
        "day": day,
        "dataset_version": DATASET_VERSION,
        "events_in": n,
        "counts": counts,
        "by_status_agent": by_status_agent,
        "by_status_stratum": by_status_stratum,
        "malicious_by_technique": mal_by_technique,
        "events_per_exec_day": events_per_exec_day,
        "dual_audit_records": dual,
        "audit_malicious_in_excluded_window": mal_in_excluded,
        "input_file": os.path.relpath(in_path, ROOT),
        "input_sha256": sha256_file(in_path),
        "output_file": os.path.relpath(out_path, ROOT),
        "output_sha256": sha256_file(out_path),
        "output_bytes": os.path.getsize(out_path),
    }
    return report, tail


# -------------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--day", help="build a single day (seedless debug mode)")
    args = ap.parse_args()

    excl_file = load_exclusions()
    file_ids = {r.get("session_id") for r in excl_file if r.get("session_id")}
    sessions_by_id, included, excluded = load_sessions(file_ids)
    if not included:
        print("no included sessions yet", file=sys.stderr)
        return 1
    official_start_ms = min(s["_start_ms"] for s in included
                            if s["_start_ms"] is not None)
    _execs, included_execs, audits = load_executions(sessions_by_id)

    excluded_idx: dict[str, IntervalIndex] = {}
    excl_pairs: dict[str, list[tuple[int, int]]] = {}
    for s in excluded:
        r = sessions_by_id[s["session_id"]]
        if r["_start_ms"] is None or r["_end_ms"] is None or not r.get("endpoint"):
            continue
        excl_pairs.setdefault(r["endpoint"], []).append(
            (r["_start_ms"] - SESS_PRE_MS, r["_end_ms"] + SESS_POST_MS))
    for h, p in excl_pairs.items():
        excluded_idx[h] = IntervalIndex(merged_intervals(p))

    # excluded windows overlapping included session spans (audit)
    overlaps = []
    for s in excluded:
        r = sessions_by_id[s["session_id"]]
        if r["_start_ms"] is None or r["_end_ms"] is None:
            continue
        w0, w1 = r["_start_ms"] - SESS_PRE_MS, r["_end_ms"] + SESS_POST_MS
        for s2 in included:
            if (s2["endpoint"] == r.get("endpoint")
                    and s2["_start_ms"] is not None
                    and s2["_start_ms"] <= w1 and s2["_end_ms"] >= w0):
                overlaps.append([s["session_id"], s2["session_id"]])
    audits["excluded_overlaps_included"] = overlaps

    machine_ids = {s["session_id"] for s in excluded}
    collection_ids = set(sessions_by_id)
    audits["exclusions_file_entries"] = len(file_ids)
    # Listed sessions that exist in the collection log must be machine-excluded.
    # Entries with no collection record (e.g., the aborted row-11 attempt) cannot
    # be dropped from a stream that has no session record; report them apart.
    audits["exclusions_file_only"] = sorted(
        (file_ids & collection_ids) - machine_ids)
    audits["exclusions_file_no_record"] = sorted(file_ids - collection_ids)
    audits["machine_only_vs_file"] = sorted(machine_ids - file_ids)
    if audits["exclusions_file_only"]:
        print(f"WARNING exclusions file only: {audits['exclusions_file_only']}",
              file=sys.stderr)

    days = sorted(f[len("events-"):-len(".ndjson.gz")]
                  for f in os.listdir(OUT)
                  if f.startswith("events-") and f.endswith(".ndjson.gz"))
    if args.day:
        days = [d for d in days if d == args.day]
        if not days:
            print(f"no parsed events for day {args.day}", file=sys.stderr)
            return 1

    all_counts = {"malicious": 0, "benign": 0, "excluded_session": 0,
                  "pre_collection": 0, "no_ts": 0}
    events_per_exec: dict[str, int] = {}
    mal_tech_total: dict[str, int] = {}
    seed: dict[str, list[int]] = {}
    day_reports = []
    for day in days:
        report, seed = build_day(day, included, included_execs, seed,
                                 official_start_ms, excluded_idx)
        day_reports.append({k: report[k] for k in
                            ("day", "events_in", "counts", "malicious_by_technique",
                             "dual_audit_records", "output_sha256")})
        for k in all_counts:
            all_counts[k] += report["counts"][k]
        for eid, c in report["events_per_exec_day"].items():
            events_per_exec[eid] = events_per_exec.get(eid, 0) + c
        for tech, c in report["malicious_by_technique"].items():
            mal_tech_total[tech] = mal_tech_total.get(tech, 0) + c
        with open(os.path.join(OUT, f"dataset-{day}.report.json"), "w") as f:
            json.dump(report, f, indent=2, sort_keys=True)
            f.write("\n")
        c = report["counts"]
        print(f"{day}: total {report['events_in']} | malicious {c['malicious']} | "
              f"benign {c['benign']} | excluded {c['excluded_session']} | "
              f"pre-collection {c['pre_collection']} | no-ts {c['no_ts']} | "
              f"dual-audit {report['dual_audit_records']}")

    zero_execs = sorted(e["exec_id"] for e in included_execs
                        if e["exec_id"] not in events_per_exec)
    summary = {
        "dataset_version": DATASET_VERSION,
        "official_start_utc": iso_ms(official_start_ms),
        "included_sessions": [s["session_id"] for s in included],
        "excluded_sessions": excluded,
        "included_execs": len(included_execs),
        "total_counts": all_counts,
        "malicious_by_technique": mal_tech_total,
        "events_per_exec": dict(sorted(events_per_exec.items())),
        "zero_event_execs": zero_execs,
        "days": day_reports,
        "audits": audits,
        "label_inputs": {
            "collections_sha256": sha256_file(COLLECTIONS),
            "executions_sha256": sha256_file(EXECUTIONS),
            "exclusions_sha256": sha256_file(EXCLUSIONS),
            "fixups_sha256": sha256_file(FIXUPS) if os.path.exists(FIXUPS) else None,
        },
    }
    with open(os.path.join(OUT, "dataset.summary.json"), "w") as f:
        json.dump(summary, f, indent=2, sort_keys=True)
        f.write("\n")

    print()
    print(f"included sessions: {len(included)} | included execs: {len(included_execs)}"
          f" | zero-event execs: {len(zero_execs)}")
    print(f"malicious by technique: {mal_tech_total}")
    print(f"totals: {all_counts}")
    if zero_execs:
        print(f"WARNING zero-event execs: {zero_execs}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
