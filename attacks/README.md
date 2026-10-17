# Attack playbooks (M3) — design

Controlled, victim-less simulation of stealthy privilege-escalation activity on the
lab endpoints, fully instrumented with ground-truth labels. Each execution is one
**malicious episode** — the unit of analysis for false-negative measurement.

## Architecture

- **attack-runner** (`192.168.122.20`) — every playbook executes from here (realistic
  source IP in the endpoints' auth logs). Holds the lab's stand-in for "leaked
  credentials" (SSH passwords for the compromised accounts).
- **orchestrator** (`attacks/orchestrate.py`, lives on attack-runner) — runs a playbook
  against a target, stamps `start_utc` / `end_utc`, writes one JSON line per execution
  to `labels/executions.jsonl` (schema: `docs/labels_schema.md`).
- **targets** — `ubuntu-ep-1` / `ubuntu-ep-2` (Linux plays) and `win-ep-1`
  (UAC play, once the VM exists).
- **host sync** — after each batch, `labels/executions.jsonl` is pulled back to the host
  repo (`~/vsct-lab/labels/`) — canonical, write-once, corrections only via
  `labels/fixups.jsonl`.

## Techniques & playbooks

| ATT&CK ID | Playbook | Target | Story | Core actions | Expected observables |
|-----------|----------|--------|-------|--------------|----------------------|
| T1548.003 | `t1548_003_sudo_abuse.sh` | Linux | Misconfigured sudoers (`labuser` has NOPASSWD on `/usr/bin/find`) | `sudo -l` → `sudo find . -exec sh -c id` → read bait file | sudo session opened (pam), find→sh process lineage, audit execve |
| T1548.002 | `t1548_002_uac_bypass.sh` (embedded PS1) | win-ep-1 | UAC bypass (fodhelper registry method) from medium-integrity admin | reg-write emulation + trusted-binary spawn + elevated action | registry write, proc spawn lineage, Windows event log |
| T1068 | `t1068_suid_exploit.sh` | Linux | Planted vulnerable SUID binary (`/usr/local/bin/backup-helper`, reads `/tmp/backup.conf` → `system()`) | write conf → run SUID → root shell → read bait file | SUID exec by non-admin, sh child, audit execve |
| T1078 | `t1078_valid_account.sh` | Linux | Leaked service-account credentials (`svc-backup`) | ssh password login → hostname/whoami/uname/ls /srv → logout | sshd "Accepted password" for svc-backup, discovery burst |

**Stealth profile (the thesis point):** all actions are single, short-lived commands
with innocuous names — no obvious "hacker" strings. Dozens of legitimate `sudo`,
`find`, and `ssh` events exist in the daily archive; detection depends on
context/lineage/temporal features, not signatures.

## Provisioning (idempotent)

- `attacks/provision-target-linux.sh` — run on each Linux endpoint (sudo):
  - `labuser` (password) + misconfig `/etc/sudoers.d/90-lab-misconfig`
    (`labuser ALL=(root) NOPASSWD: /usr/bin/find`);
  - `svc-backup` (password);
  - planted vuln: `/usr/local/bin/backup-helper` — SUID-root C program (source
    included, built on target) that reads `/tmp/backup.conf` (world-writable) and
    `system()`-executes `BACKUP_TOOL=<path>`;
  - bait data: `/srv/finance/payroll.csv` (root-only).
- `attacks/provision-runner.sh` — run on attack-runner: installs `sshpass`, writes
  the target inventory, sanity-checks reachability.

## Execution protocol

1. Benign regime for the window is set by the loadgen driver (separate); the
   orchestrator only records the `regime` tag passed to it.
2. `orchestrate.py run --playbook ID --target <ip|alias> [--regime low]` —
   executes, timestamps, appends the label line.
3. Post-run verification: locate the execution in the Wazuh archive
   (`query-archive.py` / `measure.py`; **pad the window ±10–30 s** — audit docs
   land 1–2 s after the recorded `T1`; use `match_phrase` on `full_log` for raw
   markers — `query_string` default fields exclude `full_log`), then set
   `capture_verified` with `python3 mark-verified.py <exec_id>` on the runner.
4. **Pilot (W3):** 10–20 executions across regimes/targets, ≥3 min spacing; review
   the archive for missing/weak signals → tune variants (e.g., `sudo` without `-l`,
   `find` on a different path) so the suite stays "stealthy but detectable in
   principle" before the collection run begins.

## Ethics & safety

- All "exploits" are our own planted artifacts inside a host-only VM network
  (`192.168.122.0/24`); no external targets, no real-world malware.
- The vulnerable component is authored for this lab and exists nowhere else.
- Kit stays local; nothing is published.
