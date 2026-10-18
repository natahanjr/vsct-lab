#!/usr/bin/env python3
"""VSCT Lab — M4 unattended day runner (runs on the HOST).

SUPERSEDED 2026-10-18 — the official collection driver is
`collection/run-day.sh` + `collection/week-plan.tsv` (see
docs/collection-plan.md). This file predates it and is kept for reference
only; do not use it for official collection.

Runs one day's quota of collection sessions through collect.py, in the
pre-registered matrix (docs/pre-registration.md §3):

  * ubuntu-ep-1 / ubuntu-ep-2 : {t1548_003, t1068, t1078} x {low, medium, high}
  * win-ep-1                  : {t1548_002} x {low, medium}   (no high stratum:
    the Windows agent's eventchannel ingest saturates ~20-25 archived events/s)

Target: >= 12 valid executions per (endpoint, technique, regime) — the same
bookkeeping collect.py tracks in labels/rep-counts.json. A session contributes
only if its executions ran with rc==0 AND the session passed the stratum
self-QC (`stratum_ok` true). Sessions that fail QC are excluded from the
corpus and retried once the same day, then by the next day's plan
(pre-registration §3: "noisy sessions are excluded and repeated").

Corpus state is read from labels/collections.jsonl, keeping only records whose
note carries `phase=<this phase>`. Rehearsals therefore never count toward
confirmatory targets, and pre-approval pilot/smoke records (no marker) are
ignored entirely.

The agenda is a round-robin: one session per combo per pass, most-in-deficit
first, so a day spreads coverage instead of draining one combo.

Unattended safety:
  * --max-sessions N        stop cleanly after N sessions (0 = unlimited)
  * --deadline HH:MM (UTC)  sessions must finish (incl. QC) by this time
  * --max-consec-failures   hard stop on repeated crashes / QC failures
  * a flock prevents two day-runs from overlapping
  * --phase confirmatory is refused while docs/pre-registration.md is still
    DRAFT / not frozen (PLAN rule); --force overrides and is recorded

Each run appends a summary record to labels/day-log.jsonl.

Usage:
  ./collect-day.py plan [--phase rehearsal] [--target 12]
  ./collect-day.py run  --phase rehearsal --max-sessions 4 --deadline 23:30
"""
import argparse
import datetime as dt
import fcntl
import itertools
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import collect as C  # noqa: E402  (single source of truth for matrix constants)

LABELS = os.path.join(HERE, "labels")
COLLECTIONS = os.path.join(LABELS, "collections.jsonl")
DAYLOG = os.path.join(LABELS, "day-log.jsonl")
LOCK = os.path.join(LABELS, ".collect-day.lock")
PREREG = os.path.join(HERE, "docs", "pre-registration.md")
COLLECT = os.path.join(HERE, "collect.py")

LINUX_REGIMES = ("low", "medium", "high")
WIN_REGIMES = ("low", "medium")  # pre-registration §3 (ingest ceiling)

_EP1 = [("ubuntu-ep-1", t, r) for t in C.LINUX_TECHNIQUES for r in LINUX_REGIMES]
_EP2 = [("ubuntu-ep-2", t, r) for t in C.LINUX_TECHNIQUES for r in LINUX_REGIMES]
_WIN = [("win-ep-1", t, r) for t in C.WINDOWS_TECHNIQUES for r in WIN_REGIMES]
# interleave endpoints so consecutive sessions alternate VMs
MATRIX = [m for tup in itertools.zip_longest(_EP1, _EP2, _WIN) for m in tup if m]

SESSION_OVERHEAD_S = 300  # spawn + loadgen drain + QC wait + pull (generous)


def utcnow():
    return dt.datetime.now(dt.timezone.utc)


def fmt(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def read_last_collection():
    try:
        with open(COLLECTIONS, encoding="utf-8") as f:
            lines = [l for l in f if l.strip()]
        return json.loads(lines[-1]) if lines else None
    except (OSError, json.JSONDecodeError):
        return None


def scan_collections(phase):
    """Valid executions + QC-excluded session counts for this phase marker."""
    marker = f"phase={phase}"
    valid, excluded = {}, {}
    try:
        fh = open(COLLECTIONS, encoding="utf-8")
    except OSError:
        return valid, excluded
    with fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if marker not in (rec.get("note") or ""):
                continue
            key = (rec.get("endpoint"), rec.get("technique"), rec.get("regime"))
            n_ok = sum(1 for e in rec.get("executions", []) if e.get("rc") == 0)
            if (rec.get("qc") or {}).get("stratum_ok") is True:
                valid[key] = valid.get(key, 0) + n_ok
            else:
                excluded[key] = excluded.get(key, 0) + 1
    return valid, excluded


def build_agenda(phase, target, reps_per_session):
    """Round-robin one session per combo per pass, most-in-deficit first."""
    valid, _ = scan_collections(phase)
    need = {}
    for ep, tech, reg in MATRIX:
        deficit = target - valid.get((ep, tech, reg), 0)
        if deficit > 0:
            need[(ep, tech, reg)] = deficit
    agenda = []
    while need:
        for key in sorted(need, key=lambda k: -need[k]):
            if key not in need:
                continue
            k_reps = min(reps_per_session, need[key])
            agenda.append((key[0], key[1], key[2], k_reps))
            need[key] -= k_reps
            if need[key] <= 0:
                del need[key]
    return agenda, valid


def prereg_status():
    try:
        with open(PREREG, encoding="utf-8") as f:
            txt = f.read()
    except OSError:
        return "missing"
    if "Status: DRAFT" in txt or re.search(r"Frozen:\s*\*\*not yet\*\*", txt):
        return "draft"
    return "frozen"


def deadline_hit(deadline, duration):
    """True when a session starting now could not finish before the cutoff."""
    if not deadline or deadline.lower() == "off":
        return False
    hh, mm = map(int, deadline.split(":"))
    now = utcnow()
    cut = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if now >= cut:
        return True
    return (now + dt.timedelta(seconds=duration + SESSION_OVERHEAD_S)) > cut


def session_cmd(ep, tech, reg, k, phase, duration):
    note = f"phase={phase} day={utcnow():%Y-%m-%d} m4"
    return [sys.executable, "-u", COLLECT, "run", "--endpoint", ep, "--regime", reg,
            "--technique", tech, "--reps", str(k), "--duration", str(duration),
            "--note", note]


def run_session(cmd):
    """Stream collect.py output live; return (rc, tail)."""
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, cwd=HERE, bufsize=1)
    tail = []
    for line in p.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
        tail.append(line.rstrip())
        tail = tail[-40:]
    return p.wait(), "\n".join(tail)


def run_one(job, a):
    """Execute one session and summarize it from its collections.jsonl record."""
    ep, tech, reg, k = job
    prev_sid = (read_last_collection() or {}).get("session_id")
    start = utcnow()
    rc, tail = run_session(session_cmd(ep, tech, reg, k, a.phase, a.duration))
    rec = read_last_collection()
    fresh = rec and rec.get("session_id") != prev_sid
    entry = {"endpoint": ep, "technique": tech, "regime": reg, "reps": k,
             "elapsed_s": round((utcnow() - start).total_seconds(), 1)}
    if rc != 0 or not fresh:
        entry["status"] = "crash"
        entry["error"] = tail[-300:]
        entry["trouble"] = True
        return entry
    entry["session_id"] = rec.get("session_id")
    n_ok = sum(1 for e in rec.get("executions", []) if e.get("rc") == 0)
    entry["exec_rc0"] = f"{n_ok}/{k}"
    qc_flag = (rec.get("qc") or {}).get("stratum_ok")
    entry["qc"] = {True: "ok", False: "fail", None: "none"}[qc_flag]
    entry["measured_eps"] = (rec.get("qc") or {}).get("measured_eps")
    entry["trouble"] = qc_flag is False
    return entry


def acquire_lock():
    os.makedirs(LABELS, exist_ok=True)
    fh = open(LOCK, "w")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit("another collect-day run is active (labels/.collect-day.lock)")
    return fh


def cmd_plan(a):
    valid, excluded = scan_collections(a.phase)
    agenda, _ = build_agenda(a.phase, a.target, a.reps_per_session)
    status = prereg_status()
    note = {"frozen": "FROZEN", "draft": "DRAFT (not frozen) — confirmatory "
            "runs refused until frozen", "missing": "MISSING"}[status]
    print(f"[M4 plan] phase={a.phase} · target {a.target} valid execs per "
          f"(endpoint, technique, regime) · {a.duration}s sessions")
    print(f"pre-registration: {note}")
    print()
    print(f"{'endpoint':<12} {'technique':<10} {'regime':<7} {'valid':>5} {'deficit':>7}")
    total_valid = 0
    for ep, tech, reg in MATRIX:
        v = valid.get((ep, tech, reg), 0)
        total_valid += v
        print(f"{ep:<12} {tech:<10} {reg:<7} {v:>2}/{a.target:<2} {max(0, a.target - v):>7}")
    n_sessions = len(agenda)
    est_h = n_sessions * (a.duration + SESSION_OVERHEAD_S) / 3600
    qc_excl = sum(excluded.values())
    print()
    print(f"{len(MATRIX)} combos · {total_valid}/{len(MATRIX) * a.target} valid · "
          f"agenda: {n_sessions} sessions queued (~{est_h:.1f} h incl. QC overhead)")
    if qc_excl:
        print(f"QC-excluded sessions awaiting repeat: {qc_excl}")
    for ep, tech, reg, k in agenda[:4]:
        print(f"  next: {ep} {tech} {reg} ({k} reps)")
    return 0


def cmd_run(a):
    status = prereg_status()
    if a.phase == "confirmatory":
        # 2026-10-18: confirmatory collection is driven by collection/run-day.sh
        # (frozen 45-session week-plan). Refuse here to prevent double-driving.
        print("REFUSED: the confirmatory phase is managed by collection/run-day.sh "
              "(frozen week-plan; cron installed 2026-10-18). See "
              "docs/collection-plan.md — this runbook is superseded. "
              "Use --phase rehearsal for pipeline tests only.", file=sys.stderr)
        return 2

    _lock = acquire_lock()  # noqa: F841  (held for process lifetime)
    agenda, valid = build_agenda(a.phase, a.target, a.reps_per_session)
    jobs = agenda if a.max_sessions <= 0 else agenda[:a.max_sessions]

    if a.dry_run:
        if not jobs:
            print("[dry-run] nothing to do — all combos at target.")
            return 0
        print(f"[dry-run] agenda has {len(agenda)} sessions; would run {len(jobs)}:",
              flush=True)
        for ep, tech, reg, k in jobs:
            subprocess.run(session_cmd(ep, tech, reg, k, a.phase, a.duration)
                           + ["--dry-run"], cwd=HERE)
        return 0

    if not jobs:
        print("nothing to do — all combos at target.")
        _log_day(a, [], "complete")
        return 0

    def halt_reason():
        if a.max_sessions > 0 and len(ran) >= a.max_sessions:
            return "max-sessions"
        if deadline_hit(a.deadline, a.duration):
            return "deadline"
        if consec >= a.max_consec_failures:
            return "consecutive-failures"
        return None

    start = utcnow()
    ran, retry_jobs, consec = [], [], 0
    print(f"[day] phase={a.phase} · {len(jobs)} sessions planned this run "
          f"(agenda {len(agenda)}) · deadline {a.deadline} UTC", flush=True)

    def execute(job):
        nonlocal consec
        entry = run_one(job, a)
        ran.append(entry)
        tag = entry["session_id"] if entry.get("session_id") else "NO RECORD"
        extra = f" qc={entry.get('qc', '-')}" if entry.get("qc") else ""
        print(f"  [{len(ran)}] {entry['endpoint']} {entry['technique']} "
              f"{entry['regime']} -> {tag}{extra} exec {entry.get('exec_rc0', '-')} "
              f"({entry['elapsed_s']}s)", flush=True)
        if entry["trouble"]:
            consec += 1
            combo = job[:3]
            if entry.get("qc") == "fail" and combo not in [j[:3] for j in retry_jobs]:
                retry_jobs.append(job)
        else:
            consec = 0

    stop = None
    for job in jobs:
        stop = halt_reason()
        if stop:
            break
        execute(job)
    if not stop:
        for job in retry_jobs:
            stop = halt_reason()
            if stop:
                break
            print(f"  retry: {job[0]} {job[1]} {job[2]} ({job[3]} reps)")
            execute(job)
    if not stop:
        stop = halt_reason() or "complete"

    _log_day(a, ran, stop)
    n_ok = sum(1 for e in ran if not e["trouble"])
    print(f"[day] done: {n_ok}/{len(ran)} clean · stopped={stop} · "
          f"log -> {DAYLOG}")
    return 0 if stop in ("complete", "max-sessions", "deadline") else 1


def _log_day(a, ran, stop):
    entry = {"day": utcnow().strftime("%Y-%m-%d"), "phase": a.phase,
             "started_utc": fmt(utcnow()), "ended_utc": fmt(utcnow()),
             "stopped": stop, "ran": ran}
    if a.phase == "confirmatory" and prereg_status() != "frozen":
        entry["forced_unfrozen"] = True
    os.makedirs(LABELS, exist_ok=True)
    with open(DAYLOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    for name in ("plan", "run"):
        p = sub.add_parser(name)
        p.add_argument("--phase", default="rehearsal",
                       choices=("rehearsal", "confirmatory"),
                       help="corpus marker; rehearsal never counts toward targets")
        p.add_argument("--target", type=int, default=C.TARGET_REPS,
                       help=f"valid execs per combo before it is done (default {C.TARGET_REPS})")
        p.add_argument("--reps-per-session", type=int, default=4,
                       help="attacks per session (default 4)")
        p.add_argument("--duration", type=int, default=900, help="session seconds (default 900)")
        if name == "run":
            p.add_argument("--max-sessions", type=int, default=4,
                           help="stop after N sessions in this invocation (0 = unlimited)")
            p.add_argument("--deadline", default="23:30",
                           help="UTC HH:MM; sessions must finish (incl. QC) before this (or 'off')")
            p.add_argument("--max-consec-failures", type=int, default=3,
                           help="hard stop after N consecutive crashes / QC failures")
            p.add_argument("--force", action="store_true",
                           help="allow --phase confirmatory before the pre-registration is frozen")
            p.add_argument("--dry-run", action="store_true",
                           help="print the sessions collect.py would run; no side effects")

    a = ap.parse_args()
    return cmd_plan(a) if a.cmd == "plan" else cmd_run(a)


if __name__ == "__main__":
    raise SystemExit(main())
