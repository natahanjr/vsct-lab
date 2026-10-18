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

## Change policy

After freeze, any change to this parser or schema is a post-freeze change and
is logged in `docs/pre-registration.md` §10 (exploratory if it touches the
primary endpoint).

## Run

```bash
python3 analysis/parser.py                    # all days under data/raw/
python3 analysis/parser.py --day 2026-10-18   # single day
```
