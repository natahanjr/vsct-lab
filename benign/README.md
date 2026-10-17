# Benign volume generation — design notes

## Purpose

The thesis' independent variable is **endpoint event volume**. The framework is
evaluated on how it behaves when stealthy privilege-escalation activity happens
during **low-volume** periods (<2 eps) versus busier periods. To create those
periods controllably, each endpoint gets benign load from `loadgen.py`.

## Regimes (requested; actual eps measured from archives)

| Regime | Requested eps | Notes |
|--------|---------------|-------|
| quiet  | 0 (no generator) | natural background only |
| low    | 0.5 | the regime the FN gap targets (<2 eps) |
| medium | 10  | 2–50 eps stratum |
| high   | 60  | ≥50 eps stratum |

## Sources (v0 mix: 70 / 20 / 10)

1. **syslog** — `logger -t benign-lab` (1 event/call; lands in journald, which the Wazuh agent monitors — verified on the lab VMs)
2. **web** — HTTP GET to the local web server (1 event/request in access.log)
   *requires a web server on the endpoint (install in W2)*
3. **sudo** — `sudo -n /bin/true` runs an audited command as another user
   (cloud-init user has NOPASSWD). NOTE: one invocation cascades into
   ~12–15 archive docs (pam/kernel audit records × journald + audit.log
   destinations) — see Calibration log below.

## Measurement, not trust

The generator only *requests* a rate. The actual `eps` for every analysis window
is computed from the Wazuh archive/indexer stream (per endpoint, per minute).
The CSV written by the generator (10-second buckets) is kept as a secondary
timeline for cross-checking the requested schedule.

## Calibration log

**2026-10-17 — full 5-minute series on ubuntu-ep-1 (final mapping):**

| regime | requested | emitted by loadgen | measured from archives | measured/requested |
|--------|-----------|--------------------|------------------------|--------------------|
| low    | 0.5 eps   | 149    | **1.35 eps** (418 / 310 s)   | 2.7× |
| low (no-sudo mix) | 0.35 eps | 104 (86 syslog / 18 web) | **0.34 eps** (104 / 310 s) | 1.0× |
| medium | 10 eps    | 2993   | **23.50 eps** (7285 / 310 s) | 2.4× |
| high   | 60 eps    | 17964  | **136.11 eps** (42195 / 310 s) | 2.3× |

- Values above are the **final mapping** (`cal4`, re-measured 2026-10-17 after the
  M3 provisioning with targeted audit watches); the pre-provisioning series
  measured 1.30 / 23.50 / 136.0 — unchanged within noise.
- The **no-sudo mix** row is the clean control: with `--sudo-share 0` every
  emitted event maps **1:1** to an archive doc — the 2.3–2.7× multiplier is
  entirely the sudo/session audit cascade.
- Each requested rate lands in the intended measured stratum:
  low → `<2 eps` ✔, medium → `2–50 eps` ✔, high → `≥50 eps` ✔.
- `nginx` and `logger` events map 1:1 (medium: 577 emitted / 578 measured web
  docs; high: 3622/3622). The multiplier is the sudo/session audit cascade.
- OpenSearch caps `hits.total` at 10,000 unless `track_total_hits` is set —
  `measure.py` sets it (the high regime exceeds the cap).
- ubuntu-ep-2 (lab2) cross-check, same series: low **1.72 eps** (534/311 s),
  medium **23.50 eps**, high **135.9 eps** — consistent with lab1.

**Earlier smoke test (same day, short 1–2 min bursts):** medium 10 eps → 22.9 eps;
low 0.5 eps → 2.9 eps (inflated by ~12 straggler docs from the medium burst tail).

**Telemetry-policy experiment (2026-10-17):** adding blanket
auid-filtered execve audit rules (`vsct_exec`, M3 lineage capture) multiplied the
*same* low-base burst from 1.30 to **18.3 eps** (149 emitted events → 5664
archive docs, ~14×; every benign exec emits ~12–15 audit lines across two
destinations, audit.log + journald mirror). The policy was reverted to
**targeted asset watches** (`vsct_suid` / `vsct_finance` / `vsct_conf` — fire
only on attack-relevant objects, near-zero benign cost); the final mapping is
the `cal4` series measured after that change. Deployment note: removing an audit
rules *file* does **not** unload the runtime revision — `augenrules --load`
appends without clearing. The provisioning script now flushes with `auditctl -D`
before reloading and verifies the effective rule set with `auditctl -l` (an
intermediate re-run, still contaminated by the old rule, measured 3.45 eps and
was discarded).

Composition findings (why measured > requested):

- `sudo -n /bin/true` cascades into **~12–15 archive docs per invocation**:
  6 kernel/pam audit records ×2 destinations (journald mirror + audit.log),
  plus the sudo log line and ~2 pam session lines.
- Each **SSH session** adds ~9 records (sshd / pam / systemd / audit).
- `logger` and `web` sources map **1:1** to archive docs; **no filebeat
  duplication** (verified by matching embedded log timestamps across docs).
- The cascade comes from PAM/session auditing. M3 provisioning added **targeted
  asset watches** (`vsct_suid` / `vsct_finance` / `vsct_conf`) — re-measured it
  (`cal4`): mapping unchanged within noise (see table above).

Consequence: the thesis' volume regimes are defined by **measured eps from the
archives** (never the requested rate). The 5-minute series above is the final
`--rate → measured eps` mapping for the current 70/20/10 mix; no mix change is
needed for the `<2 eps` stratum (clean low runs measure ~1.3 eps).

---

## Windows endpoint (win-ep-1)

The Windows generator (`vms/loadgen.ps1`, v2) emits benign **process spawns**
(the same primitive the Wazuh detections key on: Security 4688 with command
line) plus a token PowerShell presence (script-block 4104 + 4688). It is driven
by an Add-Type C# emitter (`VsctEmitter`):

- **proc** — console children (`whoami`, `hostname`, `cmd /c ver`,
  `cmd /c echo …`, `where cmd.exe`) spawned with
  `UseShellExecute=$false, CreateNoWindow=$true` from `-ProcThreads` workers
  (default 2), each paced to `rate/threads` with 1 ms timer resolution.
- **ps** — `powershell -NoProfile -NonInteractive -Command "Get-Date | Out-Null"`
  children, rate-capped at `-PsCap` (default 0.1/s).

### Measured characteristics (2026-10-17, this VM)

| Fact | Measurement |
|---|---|
| `Start-Process -WindowStyle Hidden` cost | ~60 ms/call (proc), ~0.6 s/call (powershell) — the *old* emitter's ceiling was ~2.2–2.4 emissions/s at medium/high |
| `powershell -NoProfile` child, end to end | **~3.6 s** each → ps emissions are capped |
| `CreateNoWindow` spawn cost (v2 path) | ~11 ms/call; two proc threads reach ~25 emissions/s |
| docs per emission | **~2** — a `conhost.exe` 4688 accompanies every console child despite `CreateNoWindow` (444 conhost vs 446 app 4688s in a 20 s probe slice) |
| agent ingest ceiling | Security log grew at ~38 events/s under a 50–60 events/s probe; archives accepted **~20–25 events/s** |
| loss behavior | **none observed** — lag only: after generation stopped, the backlog drained at ~15 eps (1998 docs / 133 s); full-period accounting 4573 archived ≈ 4136 generated + baseline |
| `@timestamp` semantics | archive/ingest time (a lagging agent's docs land in later windows) — 5-minute-rate windows absorb this |

### Windows regime policy (pre-registration §3)

| regime | requested | measured | stratum |
|---|---|---|---|
| quiet | 0 (no generator) | natural background ≈ 0.08 | low |
| low | 0.5 | **1.05** calib · **1.71** in a 900-s session (incl. orchestration churn) | low (<2) |
| moderate | 8 | **15.49** calib (same 1:1 regime in sessions) | 2–50 |
| — | (high not produced) | — | — |

The **high stratum is not produced on this endpoint**: above ~20–25 archived
events/s the agent's eventchannel ingest saturates and the measured volume
becomes ingestion-limited rather than workload-driven. T1548.002 sessions
therefore cover low + moderate; high-stratum characterization rests on the
Linux techniques (T1548.003, T1068, T1078). `collect.py` enforces this
(`WIN_REGIME_RATE`; win+high is refused with the reason).

### Calibration (final series, v2 emitter, 2026-10-17)

Series `calib2` (CSVs archived as `benign/calib2-*.csv`; markers in the session
log). Windows measured eps = archived docs in `[start marker, end marker]`
(`measure.py --agent win-ep-1`).

| regime | requested | emitted (spawns) | docs/emission | **measured** | stratum |
|---|---|---|---|---|---|
| low | 0.5 eps, 310 s | 156 (148 proc + 8 ps) | ~2.1 | **1.05 eps** (338 docs / 323 s) | low (<2) |
| moderate | 8 eps, 310 s | 2486 (2454 proc + 32 ps) | ~2.0 | **15.49 eps** (5003 docs / 323 s) | 2–50 |
| saturation probe | 30 eps, 60 s | 1278 (21.3/s — the system ceiling) | ~2.0 | 5.39 eps in-window; **2591 docs** total over [start, +4.3 min] | — |

- Low/medium are 1:1 with generation (medium accounting: 5003 archived ≈
  4972 generated + baseline) at ≤ ~16 events/s — the agent keeps up.
- The saturation probe documents why high is not produced here: the emitter
  tops at ~21–25 emissions/s on this VM, and above ~20–25 archived events/s
  the agent lags visibly (in-window capture 388; full drain 2591 ≈ generated;
  ~5 min to settle). Nothing is lost, but a high stratum from this endpoint
  would be ingestion-limited, not workload-driven.
- Idle baseline on this endpoint ≈ 0.08 eps (~26 docs per 5-min window).

