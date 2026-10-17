#!/usr/bin/env python3
"""VSCT Lab attack orchestrator — runs on attack-runner.

Runs one playbook against one target, stamps start/end UTC, appends a
ground-truth label line to labels/executions.jsonl (schema: docs/labels_schema.md
in the host repo) and keeps the playbook output in labels/exec-logs/<exec_id>.log.

Labels are only written when the playbook exits 0 (a failed connection is not a
malicious execution); use --record-failed to force a line anyway.

Usage:
  ./orchestrate.py run --playbook t1548_003 --target 192.168.122.11 --regime low
  ./orchestrate.py run --playbook t1548_002 --target 192.168.122.31 --regime quiet --rep 2
  ./orchestrate.py show
"""
import argparse
import datetime
import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
LABELS = os.path.join(HERE, "labels", "executions.jsonl")
EXEC_LOGS = os.path.join(HERE, "labels", "exec-logs")

PLAYBOOKS = {
    "t1548_003": {
        "script": os.path.join(HERE, "playbooks", "t1548_003_sudo_abuse.sh"),
        "technique": "T1548.003",
        "user": "labuser",
        "expected": [
            "sudo -l session for labuser (pam/sudo log line)",
            "sudo run of /usr/bin/find as root (USER_CMD in audit/journald)",
            "read of /srv/finance/payroll.csv by root sh (audit watch key vsct_finance)",
        ],
    },
    "t1068": {
        "script": os.path.join(HERE, "playbooks", "t1068_suid_exploit.sh"),
        "technique": "T1068",
        "user": "labuser",
        "expected": [
            "labuser writes /tmp/backup.conf (audit watch key vsct_conf)",
            "SUID exec of /usr/local/bin/backup-helper (audit exec watch key vsct_suid)",
            "root sh reads /srv/finance/payroll.csv (audit watch key vsct_finance)",
        ],
    },
    "t1078": {
        "script": os.path.join(HERE, "playbooks", "t1078_valid_account.sh"),
        "technique": "T1078",
        "user": "svc-backup",
        "expected": [
            "sshd 'Accepted password for svc-backup' from runner IP",
            "interactive session: hostname/whoami/id/uname discovery",
        ],
    },
    "t1548_002": {
        "script": os.path.join(HERE, "playbooks", "t1548_002_uac_bypass.sh"),
        "technique": "T1548.002",
        "user": "labadmin",
        "expected": [
            "sshd 'Accepted password for labadmin' from runner IP (Windows OpenSSH)",
            "scheduled task vsct-uac-agent created + run over SSH (schtasks.exe 4688)",
            "medium-integrity agent powershell.exe in the interactive session (Security 4688, medium token / deny-only admins)",
            "fodhelper.exe spawned by the agent, then an auto-elevated high-integrity fodhelper (Security 4688)",
            "elevated cmd.exe (child of fodhelper) running the hijacked ms-settings command (Security 4688)",
        ],
    },
}

HOST_SHORT = {"ubuntu-ep-1": "ep1", "ubuntu-ep-2": "ep2", "win-ep-1": "win1"}


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run")
    run.add_argument("--playbook", required=True, choices=sorted(PLAYBOOKS))
    run.add_argument("--target", required=True, help="target IP (e.g. 192.168.122.11)")
    run.add_argument("--regime", default="quiet",
                     choices=["quiet", "low", "medium", "high"])
    run.add_argument("--rep", type=int, default=1, help="repeat index for this variant")
    run.add_argument("--note", default="")
    run.add_argument("--record-failed", action="store_true",
                     help="record the label even when the playbook exits non-zero")
    sub.add_parser("show")

    a = ap.parse_args()

    if a.cmd == "show":
        if os.path.exists(LABELS):
            print(open(LABELS).read().rstrip())
        else:
            print("(no labels yet)")
        return 0

    pb = PLAYBOOKS[a.playbook]
    os.makedirs(EXEC_LOGS, exist_ok=True)

    host = {"192.168.122.11": "ubuntu-ep-1",
            "192.168.122.12": "ubuntu-ep-2",
            "192.168.122.31": "win-ep-1"}.get(a.target, a.target)
    short = HOST_SHORT.get(host, host)
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S")
    exec_id = f"{ts}-{pb['technique'].replace('.', '').lower()}-{short}-r{a.rep}"

    t0 = utc_now()
    proc = subprocess.run(["bash", pb["script"], a.target],
                          capture_output=True, text=True, timeout=300)
    t1 = utc_now()

    log_path = os.path.join(EXEC_LOGS, exec_id + ".log")
    with open(log_path, "w") as f:
        f.write(f"# exec_id: {exec_id}\n# playbook: {a.playbook} target: {a.target}\n")
        f.write(f"# rc: {proc.returncode}  window: {t0} .. {t1}\n")
        f.write("# --- stdout ---\n")
        f.write(proc.stdout)
        f.write("# --- stderr ---\n")
        f.write(proc.stderr)

    print(f"exec_id={exec_id}  rc={proc.returncode}  window={t0}..{t1}")
    print(f"log={log_path}")
    if proc.stdout.strip():
        print("--- stdout ---")
        print(proc.stdout.rstrip())
    if proc.returncode != 0:
        if proc.stderr.strip():
            print("--- stderr (head) ---")
            print("\n".join(proc.stderr.rstrip().splitlines()[:8]))
        if not a.record_failed:
            print("label NOT written (rc!=0); use --record-failed to force")
            return 1

    rec = {
        "exec_id": exec_id,
        "technique": pb["technique"],
        "tactic": "privilege-escalation",
        "host": host,
        "user": pb["user"],
        "start_utc": t0,
        "end_utc": t1,
        "regime": a.regime,
        "params": {"playbook": a.playbook, "target": a.target,
                   "rc": proc.returncode, "rep": a.rep, "note": a.note},
        "expected_observables": pb["expected"],
        "capture_verified": False,
    }
    with open(LABELS, "a") as f:
        f.write(json.dumps(rec) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
