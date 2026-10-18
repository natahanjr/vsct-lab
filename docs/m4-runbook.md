# M4 runbook — unattended collection

> **SUPERSEDED 2026-10-18** — the official collection machinery is
> `collection/run-day.sh` + `collection/week-plan.tsv`, documented in
> `docs/collection-plan.md`. This runbook documents the earlier `collect-day.py`
> scaffolding and is kept for reference only.
>
> (Late 2026-10-18: `collect-day.py --phase confirmatory` refuses outright, and
> `collect.py` enforces a single-session lock. Chronology and exclusions:
> `collection/CHANGELOG.md`, `labels/exclusions.jsonl`.)

M4 exit criterion: **"collection runs unattended (daily scheduled batch, daily
archive)"**. This runbook covers the daily machinery around `collect.py`.

## Pieces

| Script | Role |
|---|---|
| `collect.py` | one session: endpoint × regime × technique × K attacks + QC |
| `collect-day.py` | one day: builds the agenda from corpus state, runs sessions, QC-gates, retries, hard-stops |
| `sync-labels.sh` | attack-runner ground-truth labels -> host `labels/` (atomic) |
| `daily-archive.sh` | `sync-labels.sh` + `pull-archives.py` (yesterday -> `data/raw/<date>/`) |
| `m4-schedule.sh` | install/show/remove the cron block (batch + archive + weekly report) |

## Phases and the freeze gate

Every session records a `phase=` marker in its note (both in
`labels/collections.jsonl` and in the runner-side execution labels):

- `--phase rehearsal` (default): pipeline rehearsals; **never** counts toward
  targets; allowed at any time. Excluded from the corpus (pre-registration §3).
- `--phase confirmatory`: counts toward the ≥12-per-combo target; **refused
  while `docs/pre-registration.md` is still DRAFT / not frozen** unless
  `--force` is passed (recorded in `labels/day-log.jsonl`).

Agenda rule: 12 valid executions per (endpoint, technique, regime); Linux runs
{low, medium, high}, Windows {low, medium}; sessions of 4 reps / 900 s;
QC-failed sessions are repeated (same day once, else the next day's plan
re-queues them because the deficit is computed from *valid* sessions only).

## Daily commands

```bash
./collect-day.py plan                          # deficit table + agenda
./collect-day.py run --phase rehearsal --max-sessions 2 --deadline 23:30
./collect-day.py run --phase confirmatory --max-sessions 6 --deadline 23:00
```

State/artifacts:

- corpus state: `labels/collections.jsonl` (append-only, written by collect.py)
- per-invocation summary: `labels/day-log.jsonl`
- run logs: `logs/batch.log`, `logs/daily.log`, `logs/status.log` (cron)
- frozen raw archives: `data/raw/YYYY-MM-DD/` (NDJSON.gz + `manifest.json` sha256)

## Failure handling

- loader spawn fail / missing record / QC fail → session marked; consecutive
  trouble hard-stops the day (`--max-consec-failures`, default 3)
- QC-failed session → excluded from corpus, retried once the same day, then by
  the next day's plan
- crash mid-session → next day's plan recomputes the deficit and retries
- two day-runs can never overlap (`labels/.collect-day.lock`)
- confirmatory freeze: `collect-day.py` refuses to collect until
  `docs/pre-registration.md` no longer says DRAFT / not frozen

## Before the real run (checklist)

1. Supervisor approves the pre-registration → freeze it (record hash, drop the
   DRAFT marker). The day runner flips from `refused` to `ready` automatically.
2. Reset `labels/rep-counts.json` (pilot/smoke rep numbers; PLAN rule).
3. `./m4-schedule.sh install` (and confirm with `./m4-schedule.sh show`).
4. Rehearsal day already done: one full `collect-day.py run --phase rehearsal`
   + next-morning `daily-archive.sh` producing a complete `data/raw/<date>/`.
5. Collection window: sessions must finish before UTC midnight so each day's
   archive pull is complete (`--deadline` enforces this).

## Open design knob (confirm with supervisor)

Target reps are counted **per (endpoint × technique × regime)** = 12
(matching `collect.py`'s `TARGET_REPS` bookkeeping); that yields ~240 valid
executions in total. Pre-registration §7 splits data into training weeks 1–2
vs the final test week — if the test week needs its own fresh replication set,
raise `--target` (e.g. 24) before the run starts (or run a second pass); the
day runner paces whatever target is set, and everything is one flag.
