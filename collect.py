#!/usr/bin/env python3
"""VSCT Lab — controlled collection session driver (runs on the HOST).

A session = one endpoint x one benign regime x one technique x K repetitions:

  1. spawns the benign load generator on the endpoint for the session duration
     (skipped for the `quiet` regime),
  2. schedules K attack executions at randomized offsets (min gap enforced),
  3. runs each execution via the attack-runner orchestrator (ground-truth
     labels land runner-side in ~/attacks/labels/executions.jsonl),
  4. after the window closes, waits for the loadgen to exit, pulls its emission
     CSV and measures the actual volume from the Wazuh archives (self-QC),
  5. appends a session record to labels/collections.jsonl (host-side) and keeps
     the loadgen CSV under labels/loadgen-csv/.

Usage:
  ./collect.py run --endpoint ubuntu-ep-1 --regime low --technique t1068 \
      --reps 4 --duration 900 [--sudo-share 0.1] [--dry-run] [--no-qc]
  ./collect.py status
"""
import argparse
import datetime as dt
import fcntl
import json
import os
import random
import re
import shlex
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LABELS_DIR = os.path.join(HERE, "labels")
COLLECTIONS = os.path.join(LABELS_DIR, "collections.jsonl")
REP_COUNTS = os.path.join(LABELS_DIR, "rep-counts.json")
CSV_DIR = os.path.join(LABELS_DIR, "loadgen-csv")
SESSION_LOCK = os.path.join(LABELS_DIR, ".session.lock")

TARGET_REPS = 12  # M4 target: >=12 executions per technique per regime

# endpoint -> (host ssh alias, ip, wazuh agent name)
ENDPOINTS = {
    "ubuntu-ep-1": ("lab1", "192.168.122.11", "ubuntu-ep-1"),
    "ubuntu-ep-2": ("lab2", "192.168.122.12", "ubuntu-ep-2"),
    "win-ep-1": ("win1", "192.168.122.31", "win-ep-1"),
}
SHORT = {"ubuntu-ep-1": "ep1", "ubuntu-ep-2": "ep2", "win-ep-1": "win1"}

REGIME_RATE = {"quiet": 0.0, "low": 0.5, "medium": 10.0, "high": 60.0}
# win-ep-1: the agent's eventchannel ingest saturates ~20-25 archived events/s
# on this VM (2 docs per emission: process + conhost). medium is therefore
# requested at 8 eps (=> ~16 measured) and "high" is refused (see
# docs/pre-registration.md §3).
WIN_REGIME_RATE = {"quiet": 0.0, "low": 0.5, "medium": 8.0}
STRATA = {"quiet": (0.0, 2.0), "low": (0.0, 2.0),
          "medium": (2.0, 50.0), "high": (50.0, 1e9)}

LINUX_TECHNIQUES = ("t1548_003", "t1068", "t1078")
WINDOWS_TECHNIQUES = ("t1548_002",)


def utcnow():
    return dt.datetime.now(dt.timezone.utc)


def fmt(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def ssh(alias, cmd, timeout=60):
    return subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", alias, cmd],
        capture_output=True, text=True, timeout=timeout)


def wait_until(t):
    d = (t - utcnow()).total_seconds()
    if d > 0:
        time.sleep(d)


def schedule_offsets(k, duration, margin=60, gap=90):
    """K attack offsets in [margin, duration-margin], min-gap enforced."""
    for _ in range(2000):
        pts = sorted(random.uniform(margin, duration - margin) for _ in range(k))
        if all(b - a >= gap for a, b in zip(pts, pts[1:])):
            return [int(round(p)) for p in pts]
    step = (duration - 2 * margin) / max(k - 1, 1)
    return [int(margin + i * step + random.uniform(-20, 20)) for i in range(k)]


def load_rep_counts():
    if os.path.exists(REP_COUNTS):
        with open(REP_COUNTS) as f:
            return json.load(f)
    return {}


def bump_reps(endpoint, technique, regime, k):
    counts = load_rep_counts()
    key = f"{endpoint}|{technique}|{regime}"
    first = counts.get(key, 0) + 1
    counts[key] = first + k - 1
    with open(REP_COUNTS, "w") as f:
        json.dump(counts, f, indent=2, sort_keys=True)
    return first


def spawn_loadgen(alias, rate, duration, share, sid):
    out = f"/tmp/vsct-{sid}.csv"
    log = f"/tmp/vsct-{sid}-loadgen.log"
    inner = (f"nohup python3 ~/loadgen.py --rate {rate} --duration {duration} "
             f"--sudo-share {share} --out {out} </dev/null >{log} 2>&1 & "
             f"echo lg-started $!")
    r = ssh(alias, inner)
    ok = r.returncode == 0 and "lg-started" in r.stdout
    return ok, out, log, (r.stdout + r.stderr).strip()


def wait_loadgen_exit(alias, timeout=240):
    end = time.time() + timeout
    while time.time() < end:
        r = ssh(alias, "pgrep -f '[l]oadgen' >/dev/null && echo RUNNING || echo DONE",
                timeout=20)
        if "DONE" in r.stdout:
            return True
        time.sleep(10)
    return False


def pull_loadgen_files(alias, sid, out, log):
    info = {"csv_lines": None, "summary": None}
    os.makedirs(CSV_DIR, exist_ok=True)
    dest = os.path.join(CSV_DIR, sid + ".csv")
    r = subprocess.run(["scp", "-q", f"{alias}:{out}", dest],
                       capture_output=True, text=True, timeout=60)
    if r.returncode == 0:
        with open(dest) as f:
            info["csv_lines"] = sum(1 for _ in f)
    r = ssh(alias, f"grep -h emitted {log} | tail -1", timeout=20)
    if r.returncode == 0 and r.stdout.strip():
        info["summary"] = r.stdout.strip()
    return info


# --- Windows (win-ep-1) loadgen plumbing -------------------------------------

WIN_HELPERS = ("win-loadgen-run.ps1", "win-loadgen-status.ps1")


def ensure_win_helpers():
    """Keep the Windows helper scripts on the VM in sync with the repo."""
    for name in WIN_HELPERS:
        src = os.path.join(HERE, "vms", name)
        r = subprocess.run(["scp", "-q", src, f"win1:C:/Users/labadmin/{name}"],
                           capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            return False, r.stderr.strip()[-300:]
    return True, ""


def spawn_loadgen_windows(regime, rate, duration, sid):
    out = f"C:/Users/labadmin/loadgen-{sid}.csv"
    log = f"C:/Users/labadmin/loadgen-{sid}.log"
    # -Rate overrides the helper's regime preset (windows medium != linux medium)
    inner = ("powershell -NoProfile -ExecutionPolicy Bypass -File "
             "C:\\Users\\labadmin\\win-loadgen-run.ps1 "
             f"-Regime {regime} -Rate {rate} -Duration {duration} "
             f"-Out {out} -Log {log}")
    r = ssh("win1", inner, timeout=180)
    ok = r.returncode == 0 and "LG-STARTED" in r.stdout
    return ok, out, log, (r.stdout + r.stderr).strip()


def wait_loadgen_exit_windows(timeout=240):
    end = time.time() + timeout
    while time.time() < end:
        r = ssh("win1", "powershell -NoProfile -ExecutionPolicy Bypass -File "
                        "C:\\Users\\labadmin\\win-loadgen-status.ps1", timeout=120)
        if "DONE" in r.stdout:
            return True
        time.sleep(10)
    return False


def pull_loadgen_files_windows(sid, out, log):
    info = {"csv_lines": None, "summary": None}
    os.makedirs(CSV_DIR, exist_ok=True)
    dest_csv = os.path.join(CSV_DIR, sid + ".csv")
    dest_log = os.path.join(CSV_DIR, sid + ".log")
    subprocess.run(["scp", "-q", f"win1:{out}", dest_csv],
                   capture_output=True, text=True, timeout=60)
    subprocess.run(["scp", "-q", f"win1:{log}", dest_log],
                   capture_output=True, text=True, timeout=60)
    if os.path.exists(dest_csv):
        with open(dest_csv) as f:
            info["csv_lines"] = sum(1 for _ in f)
    if os.path.exists(dest_log):
        with open(dest_log) as f:
            lines = [l.strip() for l in f if l.strip()]
        done = [l for l in lines if "loadgen done" in l]
        info["summary"] = done[-1] if done else (lines[-1] if lines else None)
    return info


def run_attack(technique, ip, regime, rep, note):
    inner = (f"cd ~/attacks && python3 orchestrate.py run --playbook {technique} "
             f"--target {ip} --regime {regime} --rep {rep} --note {shlex.quote(note)}")
    r = ssh("attack", inner, timeout=420)
    out = r.stdout + r.stderr
    m = re.search(r"exec_id=(\S+)\s+rc=(-?\d+)\s+window=(\S+)\.\.(\S+)", out)
    if not m:
        return {"exec_id": None, "rc": None, "t0": None, "t1": None,
                "error": out.strip()[-400:]}
    return {"exec_id": m.group(1), "rc": int(m.group(2)),
            "t0": m.group(3), "t1": m.group(4)}


def measure_eps(agent, t0, t1):
    r = subprocess.run(
        ["python3", os.path.join(HERE, "measure.py"), "--agent", agent,
         "--from", t0, "--to", t1],
        capture_output=True, text=True, timeout=180)
    m = re.search(r"actual eps\s*:\s*([0-9.]+)", r.stdout)
    return float(m.group(1)) if m else None


def cmd_run(a):
    if a.endpoint not in ENDPOINTS:
        print(f"unknown endpoint {a.endpoint!r}", file=sys.stderr)
        return 2
    alias, ip, agent = ENDPOINTS[a.endpoint]
    is_win = a.endpoint == "win-ep-1"
    allowed = WINDOWS_TECHNIQUES if is_win else LINUX_TECHNIQUES
    if a.technique not in allowed:
        print(f"technique {a.technique!r} is not valid for endpoint "
              f"{a.endpoint!r}", file=sys.stderr)
        return 2
    if a.reps < 1 or a.duration < 240:
        print("reps>=1 and duration>=240 required", file=sys.stderr)
        return 2

    rate = REGIME_RATE[a.regime]
    if is_win:
        if a.regime == "high":
            print("win-ep-1: no high regime — the agent's eventchannel ingest "
                  "saturates ~20-25 archived events/s on this VM, so measured "
                  "volume above that would be unreliable "
                  "(docs/pre-registration.md §3).", file=sys.stderr)
            return 2
        rate = WIN_REGIME_RATE.get(a.regime, rate)
    # low/quiet sessions default to the no-sudo clean mix (1:1 mapping — safer
    # margin inside the <2 eps stratum); medium/high keep the default 10% share.
    # The sudo share is a Linux-endpoint concept (Windows sessions: None).
    default_share = 0.0 if rate < 2 else 0.1
    share = a.sudo_share if a.sudo_share is not None else default_share
    if is_win:
        share = None
    offsets = schedule_offsets(a.reps, a.duration)
    sid = f"{utcnow().strftime('%Y%m%dT%H%M%S')}-{a.regime}-{SHORT[a.endpoint]}-{a.technique}"
    lo, hi = STRATA[a.regime]

    if a.dry_run:
        print(f"[dry-run] session {sid}")
        print(f"  endpoint={a.endpoint} ({alias}, {ip}) agent={agent}")
        print(f"  regime={a.regime} rate={rate} sudo-share={share} "
              f"duration={a.duration}s reps={a.reps}")
        print(f"  attack offsets (s): {offsets}")
        counts = load_rep_counts()
        first = counts.get(f"{a.endpoint}|{a.technique}|{a.regime}", 0) + 1
        print(f"  rep numbers would be: {list(range(first, first + a.reps))}")
        print(f"  stratum check: expect measured eps in [{lo}, {hi})")
        return 0

    first_rep = bump_reps(a.endpoint, a.technique, a.regime, a.reps)
    t0 = utcnow()
    record = {
        "session_id": sid, "endpoint": a.endpoint, "ip": ip, "agent": agent,
        "regime": a.regime, "requested_eps": rate, "sudo_share": share,
        "duration_s": a.duration, "start_utc": fmt(t0),
        "start_rep": first_rep, "technique": a.technique,
        "attack_offsets_s": offsets, "executions": [], "loadgen": {},
        "qc": {"measured_eps": None, "stratum_ok": None}, "note": a.note,
    }

    if rate > 0:
        if is_win:
            dep_ok, dep_msg = ensure_win_helpers()
            if dep_ok:
                ok, out, log, msg = spawn_loadgen_windows(a.regime, rate, a.duration, sid)
            else:
                ok, out, log = False, None, None
                msg = f"helper deploy failed: {dep_msg}"
        else:
            ok, out, log, msg = spawn_loadgen(alias, rate, a.duration, share, sid)
        record["loadgen"] = {"spawned": ok, "spawn_msg": msg, "csv": out, "log": log}
        if not ok:
            print(f"WARN: loadgen spawn failed: {msg}", file=sys.stderr)
        extra = "" if is_win else f", sudo-share {share}"
        print(f"loadgen started on {a.endpoint} ({rate} eps{extra})")
    else:
        record["loadgen"] = {"spawned": False}
        print(f"quiet session on {a.endpoint} (no loadgen)")

    print(f"session {sid}: window {fmt(t0)} .. +{a.duration}s, "
          f"{a.reps} x {a.technique} at offsets {offsets}")
    for i, off in enumerate(offsets):
        wait_until(t0 + dt.timedelta(seconds=off))
        rep = first_rep + i
        res = run_attack(a.technique, ip, a.regime, rep, f"session {sid} {a.note}".strip())
        res["scheduled_offset_s"] = off
        record["executions"].append(res)
        state = "ok" if res.get("rc") == 0 else "FAILED"
        print(f"  [{i+1}/{a.reps}] +{off}s rep={rep} {res.get('exec_id')} rc={res.get('rc')} {state}")

    wait_until(t0 + dt.timedelta(seconds=a.duration))
    t_end = utcnow()
    record["end_utc"] = fmt(t_end)
    if rate > 0:
        if not record["loadgen"].get("csv"):
            record["loadgen"]["exited_cleanly"] = False
        elif is_win:
            record["loadgen"]["exited_cleanly"] = wait_loadgen_exit_windows()
            record["loadgen"].update(
                pull_loadgen_files_windows(sid, record["loadgen"]["csv"], record["loadgen"]["log"]))
        else:
            record["loadgen"]["exited_cleanly"] = wait_loadgen_exit(alias)
            record["loadgen"].update(
                pull_loadgen_files(alias, sid, record["loadgen"]["csv"], record["loadgen"]["log"]))

    if not a.no_qc:
        print("QC: waiting 120 s for indexing, then measuring actual eps ...")
        time.sleep(120)
        qc_to = fmt(t_end + dt.timedelta(seconds=60))
        eps = measure_eps(agent, fmt(t0), qc_to)
        record["qc"]["measured_eps"] = eps
        record["qc"]["window"] = f"{fmt(t0)}..{qc_to}"
        if eps is not None:
            ok = (lo <= eps < hi)
            record["qc"]["stratum_ok"] = ok
            print(f"QC: measured {eps} eps  (target stratum [{lo}, {hi})) "
                  f"{'OK' if ok else 'OUT OF STRATUM'}")

    os.makedirs(LABELS_DIR, exist_ok=True)
    with open(COLLECTIONS, "a") as f:
        f.write(json.dumps(record) + "\n")
    n_ok = sum(1 for e in record["executions"] if e.get("rc") == 0)
    print(f"session {sid} done: {n_ok}/{a.reps} executions rc=0; "
          f"record -> {COLLECTIONS}")
    return 0


def cmd_status(a):
    counts = load_rep_counts()
    if not counts:
        print("(no collections yet)")
        return 0
    print(f"{'endpoint':<12} {'technique':<10} {'regime':<7} {'done':>4} / {TARGET_REPS}")
    for key in sorted(counts):
        ep, tech, regime = key.split("|")
        done = counts[key]
        flag = "" if done >= TARGET_REPS else f"  ({TARGET_REPS - done} to go)"
        print(f"{ep:<12} {tech:<10} {regime:<7} {done:>4} / {TARGET_REPS}{flag}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run")
    run.add_argument("--endpoint", required=True, choices=sorted(ENDPOINTS))
    run.add_argument("--regime", required=True, choices=sorted(REGIME_RATE))
    run.add_argument("--technique", required=True,
                     choices=sorted(LINUX_TECHNIQUES + WINDOWS_TECHNIQUES))
    run.add_argument("--reps", type=int, default=4)
    run.add_argument("--duration", type=int, default=900, help="session seconds")
    run.add_argument("--sudo-share", type=float, default=None,
                     help="override the benign sudo share (default: 0 for low/quiet, 0.1 otherwise)")
    run.add_argument("--note", default="")
    run.add_argument("--dry-run", action="store_true")
    run.add_argument("--no-qc", action="store_true")
    sub.add_parser("status")

    a = ap.parse_args()
    if a.cmd == "status":
        return cmd_status(a)
    # Operational invariant: one session at a time (docs/collection-plan.md).
    # Guards against overlapping sessions from any driver (run-day.sh, manual
    # collect.py invocations, ...).
    os.makedirs(LABELS_DIR, exist_ok=True)
    _lock = open(SESSION_LOCK, "w")
    try:
        fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("ERROR: another collection session is already running "
              "(labels/.session.lock is held) — refusing to start. "
              "Wait for it to finish, then retry.", file=sys.stderr)
        return 3
    print(f"session lock acquired ({os.path.relpath(SESSION_LOCK, HERE)})",
          flush=True)
    return cmd_run(a)


if __name__ == "__main__":
    raise SystemExit(main())
