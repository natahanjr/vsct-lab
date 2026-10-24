# `pipeline/` — live VSCT path (F2, Option C)

**Status (2026-10-21):** working end-to-end on the lab stack; artifact export
and feature parity validated.  This is **not** a confirmatory result: the
current artifact is tagged `dev`.  The `w12` artifact is exported at A5/A6
from the frozen corpus and only that one may be used in the thesis demo.

## What it does

```
Wazuh manager (Docker 4.14.9, untouched)
  agents -> rules -> alerts -> wazuh-alerts-* (indexer, read-only)
                                            |
                             indexer_poller.py  (poll @timestamp asc)
                                            v
                                  Redis Streams  vsct:alerts
                                            |
                                    service.py  (consumer group)
                                  streaming features + stratum tracker
                                            |
                                  frozen scorer (model + thresholds)
                                            v
                          vsct-enriched-YYYY.MM.DD  (indexer write-back)
```

No changes to the manager container, the compose project, the agent side or
the nightly collection path.  The write-back goes to a **separate index**,
idempotent by original `doc_id`.  Label fields (`status`, `techniques`,
`exec_ids`, the offline `stratum`) are stripped before write-back: the live
path never sees ground truth.

## Evidence so far

| Check | Result |
|---|---|
| Feature parity vs frozen offline builder (`--validate-day 2026-10-17`) | **252,695 / 252,695 events exact, 0 mismatches**; 753 ev/s single core |
| Streaming feature builder | time-sorted replay; 60 s bucket closure; live stratum from trailing 5-min rate |
| Live replay of a T1548.002 session (`20261018T040847-low-win1-t1548_002`, 600 s warmup) | 2,174 records through Redis; 769 alerts; scoring p95 **9.3 ms/event**; event-to-enriched p95 30.8 s (bucket wait) |
| Real Wazuh alerts (last 20 min, 2026-10-21) | 83 alerts ingested from `wazuh-alerts-4.x-2026.10.21`; 18 alerts; 83 docs written to `vsct-enriched-2026.10.21`; scoring p95 18.7 ms |
| **Continuous live-attack demo, official batch #9** (2026-10-23) | 5,480 real alerts scored while sessions #20–21 ran; scoring p95 12.6 ms; event-to-enriched p95 60.4 s; 5,480 docs written back; 9 flags inside the T1068 execution window; collection unaffected (QC 22.89/22.96) |

The dev artifact (`pipeline/artifacts/dev-C4`) is trained on the partial
corpus and **must not** be used for any thesis number.

## Runbook

```bash
PY=~/.venvs/vsct-analysis/bin/python

# 1. export artifacts (dev now; after A6 use --tag w12 and the frozen ids rule)
$PY pipeline/export_artifacts.py --condition C4 --tag dev \
    --calib-rule ids:<sid>,<sid>

# 2. correctness gate (must be 0 mismatches)
$PY pipeline/replay.py --validate-day 2026-10-17

# 3a. demo from recorded data
$PY pipeline/service.py --artifacts pipeline/artifacts/dev-C4 \
    --idle-exit 15 --out /tmp/vsct-enriched.ndjson &
$PY pipeline/publish.py --day 2026-10-18 \
    --session 20261018T040847-low-win1-t1548_002 --pre 600 --rate 50

# 3b. demo on real Wazuh alerts (write-back to the indexer)
$PY pipeline/service.py --artifacts pipeline/artifacts/dev-C4 \
    --writeback --idle-exit 25
$PY pipeline/indexer_poller.py --minutes 20 --once --size 2000

# check
curl -k -s -u admin:SecretPassword \
  "https://localhost:9200/_cat/indices/vsct-enriched-*?h=index,docs.count"
```

## Files

| File | Role |
|---|---|
| `live_features.py` | streaming re-implementation of `analysis/features.py` (step3-v2), validated exactly |
| `stratum.py` | trailing 5-minute rate → low/moderate/high (§2 semantics) |
| `export_artifacts.py` | fit + calibrate + export `model.joblib` / `vocab.json` / `artifacts.json` |
| `scorer.py` | load frozen artifacts, verify hash, score + threshold |
| `service.py` | Redis consumer → features → score → enrichment → write-back |
| `publish.py` | replay a recorded window into Redis (demo / benchmark) |
| `indexer_poller.py` | real `wazuh-alerts-*` → Redis (read-only) |
| `writeback.py` | bulk write to `vsct-enriched-*` (stdlib only) |

## Latency split (important for §3.8 / §8)

The feature contract assigns each event the aggregates of its whole 60 s
bucket, so the live path must close the bucket before it can score.  Two
numbers are therefore reported separately and will be in the thesis:

* **scoring latency** — feature vector → model score → calibrated decision
  (the p95 < 100 ms acceptance criterion; measured 9–19 ms so far, dev);
* **event-to-enriched latency** — includes up to 60 s of bucket closure
  (measured p95 ≈ 26–31 s in the demo).

Claiming the first as the second would be dishonest; both are measured.

## Phase plan (Option C)

| Phase | Window | Deliverable | Gate |
|---|---|---|---|
| P1 | 21–24 Oct | artifacts, streaming features, scorer, broker | **feature parity passed** |
| P2 | 24–26 Oct | live path on T1548.002 + real-alert demo + runbook | working by 26 Oct |
| P3 | 28 Oct–4 Nov | ≥ 500 eps benchmark on **frozen w12** artifacts, write-back latency, deployment guide | after A6 |
| P4 | 4–12 Nov | guide + §3.7 text with measured numbers | results in hand |

**Non-negotiables:** A5/A6 (27–28 Oct) and the test week (28 Oct–4 Nov) are
fixed; the benchmark never runs during a collection batch (20:30–21:30 EAT);
the manager container is never modified; no test-week outcome data is used.
