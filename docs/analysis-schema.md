# Analysis — canonical event schema (Step 1)

**Status:** v1 (2026-10-18). Part of the analysis pipeline that will be frozen
and hashed (`docs/analysis-code.sha256`) before session #31 (test week).
Data-layer contract only — feature lists are defined later in the pipeline
code (per pre-registration §5).

## Source

Frozen raw archives pulled by `pull-archives.py`:

```
data/raw/<YYYY-MM-DD>/archives.ndjson.gz   (immutable; never edited)
```

Each line is an Elasticsearch export of one `wazuh-archives-*` document:

```json
{"_id": "<export id>", "doc": { ...wazuh archive fields... }}
```

The actual Wazuh fields live under `doc`. `parser.py` reads this format and
emits canonical events; the raw files stay untouched.

## Inclusion policy (machine-checkable)

1. **Endpoints only** — `doc.agent.name ∈ {ubuntu-ep-1, ubuntu-ep-2, win-ep-1}`.
   Manager/internal docs (`wazuh.manager`, etc.) are counted and dropped
   (rationale: pre-registration §2 — "an archived telemetry document **from a
   lab endpoint**").
2. **Dedupe by `_id`** — first occurrence wins; duplicates counted (0 observed
   as of 2026-10-18; guard is for restart/pull robustness).
3. **Order** — input (export) order preserved.
4. Session-level exclusions (rehearsal / QC-fail sessions) are **not** applied
   here; they belong to the dataset stage (`analysis/dataset.py`), which drops
   an excluded session's executions **and** its session window
   (`docs/collection-plan.md` §Exclusions).

## Canonical record (one JSON object per line, gzip-compressed)

| Field | Type | Notes |
|---|---|---|
| `doc_id` | str | export `_id`; unique key of the event |
| `ts` | str \| null | ingestion time `doc.@timestamp` (ISO-8601 ms, UTC, `Z`) — **primary time key** for windows/strata (skew absorbed by label padding, pre-registration §2) |
| `ts_epoch_ms` | int \| null | `ts` as epoch milliseconds (null if unparsable; counted in report) |
| `ts_src` | str \| null | best-effort **source** event time: Windows `data.win.system.systemTime` (truncated to µs); Linux audit epoch from `full_log` `msg=audit(<epoch>:…)`. Not a key — diagnostic/skew only |
| `agent` | str | endpoint name |
| `agent_id` | str \| null | Wazuh agent id (`001`…) |
| `platform` | str | `linux` \| `windows` |
| `decoder` | str \| null | `doc.decoder.name` (e.g. `auditd`, `windows_eventchannel`, `sudo`, `pam`) |
| `location` | str \| null | log source (`/var/log/audit/audit.log`, `EventChannel`, …) |
| `rule_id` | str \| null | `doc.rule.id` (string form) |
| `rule_level` | int \| null | `doc.rule.level` |
| `rule_groups` | list[str] \| null | `doc.rule.groups` |
| `rule_description` | str \| null | `doc.rule.description` |
| `full_log` | str | raw line as archived (used for verification/marker checks) |
| `data` | obj \| null | raw `doc.data` as archived — audit fields at `data.audit.*`; Windows fields at `data.win.eventdata.*` (camelCase keys) / `data.win.system.*` |

`rule` is absent for many low-level events (predecoder/decoder-only docs); all
rule fields are therefore nullable. `data` is kept lossless; per-feature
extraction happens downstream.

## Output

```
analysis/out/events-<day>.ndjson.gz      # canonical events (deterministic)
analysis/out/events-<day>.report.json    # counts + input/output SHA-256
```

Determinism: gzip `mtime=0`, sorted JSON keys, stable separators → identical
bytes on re-run for identical input. The report's `output_sha256` is the hash
to quote in bookkeeping.

## Reconciliation contract

For every day:

```
raw_lines = kept + skipped_non_endpoint + duplicates + malformed
```

`parser.py` aborts if the identity fails; `report.json` records every term,
plus per-agent/platform breakdowns and `missing_timestamp` count.

## Step 2 — labeled dataset (`analysis/dataset.py`)

Inputs: canonical events (Step 1) + `labels/collections.jsonl` (sessions),
`labels/executions.jsonl` (executions; `labels/fixups.jsonl` applied at load
when present) and `labels/exclusions.jsonl` (human-audit cross-check only).

**Included session rule** (machine-checkable, `collection-plan.md`): note
starts with `official collection` **and** `qc.stratum_ok == true` **and** no
`phase=rehearsal`. All other sessions' windows are dropped **with a guard**
(`[start − 10 s, end + 180 s]`) so excluded sessions cannot leak events into
benign pools.

**Classification priority per event:**

1. `pre_collection` — ts before the first included session start
   (pre-registration §3: pre-M4 calibration / pre-approval smokes excluded).
2. `malicious` — ts inside `[t0 − 10 s, t1 + 30 s]` of an included,
   `capture_verified` execution (same geometry as `collection/verify-day.py`);
   annotated `exec_ids`, `techniques`, `session_id`, `week`.
3. `excluded_session` — inside a non-included session's guarded window.
4. `benign` — everything else after collection start (attributed to its
   included session when inside one).

**Volume stratum**: trailing 5-minute rate of the event's own endpoint,
`count(ts ∈ (ts − 300 s, ts]) / 300` — literal reading of pre-registration §2
("measured, not requested"): **all archived events count, including the
attack's own churn**. Bands: low < 2, moderate 2–50, high ≥ 50 eps. Rates are
seeded across day boundaries from the previous day's last 5 minutes (exact,
deterministic; same-millisecond ties counted exactly).

**Fields added per record**: `status`, `stratum`, `eps_5m`, `exec_ids`,
`techniques`, `session_id`, `week`, `dual_audit` (Linux dual-ingest flag,
secondary sensitivity analyses only).

**Outputs**: `dataset-<day>.ndjson.gz` + `.report.json` per day and
`dataset.summary.json` (global accounting incl. per-execution event counts,
zero-event executions, label-input hashes). Counts identity
`sum(counts) == events_in` is enforced (abort otherwise).

**Validation (2026-10-18 build)**: 7 included sessions, 31 included
executions, **0 zero-event executions**; Oct 18: 18,698 malicious
(2,228 low / 16,470 moderate), 53,124 benign, 6,777 excluded-session, 2,132
pre-collection, 0 no-ts; Oct 17 fully pre-collection (252,695 events; the
2,132 pre-collection events on Oct 18 are the idle 00:00–02:39Z stretch
before session W1 #1). Label spot-check: all marker-bearing events of a t1068
execution fall inside its labeled window (verifier's query modes reconciled
against ours).

## Data notes (observed, 2026-10-18)

- **Linux audit dual ingest.** Kernel audit records arrive via two paths:
  `/var/log/audit/audit.log` (decoder `auditd`, format
  `type=… msg=audit(<epoch>:<id>)`) and `journald` (journald audit transport
  format, misdecoded as `solaris_bsm`). Matching on `(audit-type, pid, ses)`
  shows ~95.8 % of the Oct 18 journald events have an audit.log counterpart
  (17,324 matched pairs). Per pre-registration §2 the unit of analysis is the
  **archived document**, so both copies are kept and counted as separate
  events (detection-layer reality). The dataset stage may derive an internal
  duplicate flag for sensitivity analyses (secondary reporting only — never
  used to alter the primary stream).
- **Windows** events have a single source (`EventChannel`).
- **`ts_src` coverage** is partial by construction (27.4 % on Oct 18):
  Windows `system.systemTime`, audit.log epoch; journald lines carry no epoch.
- **Decoder anomalies** are preserved as observed (e.g. journald audit lines
  decoded as `solaris_bsm`, many journald docs with no decoder). Downstream
  features consume decoder/location as-is.
- **Trailing-rate behavior (measured, not requested).** Because the event
  stratum is the *measured* trailing rate: (a) medium sessions show a
  low-stratum lead-in ramp (~first 26 s) and ramp-classified early attack
  windows (≈6–10 eps at +90 s, steady ≈23 eps after ~5 min); (b) the Windows
  low-session execution's own ~400-event churn partially self-elevates the
  local rate — the first moderate event appears at +29 s of the window as the
  trailing rate crosses 2.0 eps (249 low / 146 moderate of 395 window events).
  Both are faithful to §2, identical for every condition (paired design), and
  reported as measurement characteristics (thesis limitations material).
- **Dual-ingest flag scope.** `dual_audit` is signature-based within a single
  day; journald records without a `type/pid/ses` signature and pairs split
  across midnight are not flagged (rare; secondary analysis only).

## Change policy

After freeze, any change to this parser or schema is a post-freeze change and
is logged in `docs/pre-registration.md` §10 (exploratory if it touches the
primary endpoint).

## Run

```bash
python3 analysis/parser.py                    # all days under data/raw/
python3 analysis/parser.py --day 2026-10-18   # single day
```
