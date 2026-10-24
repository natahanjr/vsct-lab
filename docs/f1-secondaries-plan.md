# F1 — secondary analyses: §10 entry + implementation plan

**Status:** **APPROVED — delegated authority, 2026-10-21.** Frozen as §10
entry 5 + Appendix B (`docs/pre-registration.md`); hash chain updated
(`docs/pre-registration.sha256`). Implementation: `analysis/evaluate.py`
(`execution_level`, `cluster_robust_primary`, `end_to_end`, `alert_volume`,
`--budget`). The supervisor is unreachable until November 2026 and delegated
the pre-freeze decisions on 2026-10-21 ("do by yourself", reported by the
candidate); **countersignature pending — no supervisor signature is claimed.**
The §10 row text proposed in §2 below was superseded by the actual entry 5
(entry 4 had already recorded the secondaries); Appendix B was appended as
drafted in §3.

**Scope:** pre-test-week only. No test-week outcome data has been used. The
primary endpoint and §8 decision rule are **unchanged**.

**Decision needed by:** **2026-10-28 12:00 EAT** (A5 opens after batch #13,
~2026-10-27 21:20 EAT; A6 freeze must finish before the boundary batch at
**2026-10-28 20:30 EAT**).

**Related:** `docs/pre-registration.md` §8/§10, `docs/thesis-alignment.md` §4,
`docs/run-recipe.md`, `docs/analysis-schema.md` Step 5.

---

## 0. One-paragraph summary

Pre-registration v1.0 froze an **event-level** paired test of the low-volume
ML-layer FNR (C4 vs C1) at the matched aggregate 5 % benign-FP budget. The
thesis (§3.8, Table 3.2) describes an **execution-level** paired test with
cluster-robust confidence intervals, with event-level results descriptive, and
lists end-to-end rule-stage FNR and alert-volume reduction as secondaries. F1
reconciles the two without touching the confirmatory decision: the
pre-registered primary stays event-level; execution-level detection, rule-stage
FNR, and alert-volume become **pre-specified secondaries** via a §10 append,
with the frozen definitions in a new pre-registration Appendix B. The additions
are descriptive/robustness analyses: no alpha spending, no change to the
success/partial thresholds, and no test-week data used to design them.

---

## 1. Why a §10 append is needed

- Pre-registration v1.0 §8 (approved 2026-10-18) defines the primary endpoint
  as the relative reduction in **event-level** low-volume ML-layer FNR, C4 vs
  C1, with a one-sided exact McNemar test and an event-level bootstrap CI.
- Thesis §3.8 specifies **execution-level** testing with a one-sided paired
  test and a **cluster-robust** bootstrap, and describes event-level results
  as descriptive. It also names end-to-end FNR (rule-stage misses) and
  alert-volume reduction vs rule-based Wazuh among the secondaries.
- The two are not in conflict on the direction of the claim, but they are
  different units of analysis. Leaving the gap undocumented would make the
  thesis results and the frozen protocol look inconsistent.
- Recommended resolution (F1): **keep the primary unchanged**, add the
  thesis-aligned lenses as secondaries, and write the definitions into the
  frozen record. This preserves the confirmatory test and gives the thesis the
  execution-level and end-to-end results it promises.

**Not recommended:** changing the primary endpoint to execution-level after
the pre-registration was approved and after collection started. That would
require a §10 entry touching the primary endpoint and would force the results
to be reported as exploratory.

---

## 2. Proposed §10 entry (exact text)

Append as a new row at the **end** of the §10 table (do not edit earlier rows).
Replace `2026-10-__` with the actual sign-off date (EAT).

```markdown
| 2026-10-__ | **Secondary analyses added (pre-test-week), not an endpoint change:** (i) execution-level detection — an execution is detected by condition c iff at least one event in its padded window `[t0 − 10 s, t1 + 30 s]` is alerted by c; paired by execution, one-sided exact McNemar (α = 0.05) and a 95 % session-clustered bootstrap CI; (ii) end-to-end rule-stage FNR — a rule alert is a Wazuh rule match (`rule_id` present; `rule_level` recorded) in the window; report rule-only and rule-or-ML FNR at event and execution level; (iii) alert-volume comparison — rule alerts vs C1/C4 ML alerts at each condition's matched 5 % benign-FP threshold, per session and stratum. The pre-registered event-level primary is retained; the thesis's execution-level test is added as a secondary robustness lens. Secondaries are descriptive, no alpha spending; the §8 decision rule is unchanged. Definitions: Appendix B; implementation `analysis/secondaries.py`, frozen at A6. | Aligns pre-reg v1.0 with thesis §3.8/Table 3.2 (execution-level paired test + cluster-robust CI; event-level descriptive) and the §8 secondaries (end-to-end/rule-stage misses; alert-volume reduction vs rule-based Wazuh). The supervisor approved the thesis with that wording. No test-week outcome data used (test week not started at this entry). | None on the primary endpoint, hypotheses, or success/partial thresholds. Analysis code added and hashed before A6; the test week is scored once. The pre-registration hash chain is updated after this append. |
```

**Hash-chain step after appending:** compute the new SHA-256 of
`docs/pre-registration.md`, then append to `docs/pre-registration.sha256`:

```text
2026-10-__  §10 entry 2 — F1 secondary analyses (execution-level, rule-stage,
            alert-volume); pre-test-week
            file SHA-256 after append:
            <sha256>
```

The v1.0 approved hash (`b4dae188…`) and the entry-1 hash (`9bd169c1…`) stay
recorded; the chain is append-only.

---

## 3. Proposed pre-registration Appendix B (normative definitions)

Append after Appendix A. This section is the exact text proposed for the
frozen record; the implementation notes in §4 are not normative.

```markdown
## Appendix B — F1 secondary analyses (normative definitions)

Added via §10 entry 2 before the test week. These are secondary analyses:
they do not change the primary endpoint, the decision rule, or the success
thresholds. All metrics use the same frozen test split and score exports as
the primary; no refit and no threshold change.

### B.1 Primary (unchanged)

The primary endpoint remains §8's relative reduction in the event-level
low-volume ML-layer FNR, C4 vs C1, at the matched 5 % aggregate benign-FP
budget, with the one-sided exact McNemar test and event-level bootstrap CI.
The verdict procedure is unchanged.

### B.2 S1 — execution-level detection

- **Unit:** an included, `capture_verified` execution of a test-week session.
- **Window:** `[t0 − 10 s, t1 + 30 s]` (same geometry as the dataset stage).
- **Detection:** condition c detects execution e iff at least one event whose
  `exec_ids` contains e has `alert_c = 1`. An event in overlapping execution
  windows counts for each execution it is attributed to.
- **Pairing:** the same execution set is used for C1 and C4; FN status is
  paired by `exec_id`.
- **Test:** one-sided exact McNemar, H1 = C4 detects more executions than C1
  (b = C1-miss/C4-detect, c = C1-detect/C4-miss), α = 0.05.
- **CI:** 95 % percentile **session-cluster** bootstrap. Resample test sessions
  with replacement (cluster = `session_id`), 10,000 replicates, recompute
  Δ_exec = 1 − FNR_C4/FNR_C1 on the replicate, and take the 2.5/97.5
  percentiles. Replicates with FNR_C1 = 0 are excluded and the valid count is
  reported. Clustering by session accounts for correlation among executions
  from the same session.
- **Strata:** execution stratum = the session's planned regime (`low` /
  `medium` / `high`, mapped to low/moderate/high), QC-confirmed by measured
  eps.
- **Reporting:** overall, per technique, and per stratum: N executions, N
  sessions, FNR per condition, Δ, b/c, one-sided p, 95 % CI, valid bootstrap
  replicates. This is a secondary lens; the primary verdict is unchanged.

### B.3 S2 — end-to-end rule-stage FNR

- **Rule alert definition:** an event with `rule_id` present (a Wazuh rule
  matched and alerted); `rule_level` is recorded. The main definition uses any
  rule match. Sensitivity: `rule_level ≥ 3` (and ≥ 10 if non-empty).
- **Event-level:** among malicious test events, rule-only FNR = fraction with
  no rule alert; rule-or-ML FNR = fraction with neither a rule alert nor an
  ML alert for condition c (c = C1, C4). Report both, with counts.
- **Execution-level:** execution e is rule-detected iff at least one event in
  its window has a rule alert; rule-or-ML detection is the union. Report
  rule-only and rule-or-ML FNR (C1, C4) and a paired exact McNemar for
  rule+C4 vs rule-only (descriptive; if rule-only FNR = 0, the test is
  uninformative and is reported as such).
- **Interpretation:** a "rule-stage miss" is a malicious event/execution with
  no stock-rule alert; "end-to-end" means the stock rule layer OR the ML layer.
  The rule layer is not at the 5 % FP budget, so rule-combined FP/alert volume
  is reported alongside and is not compared as a matched-budget result.
- **Limitation:** this credits any stock rule match in the window; it is
  generous to the rule layer and is **not** an ATT&CK-technique-specific rule
  coverage metric. A MITRE-mapped rule analysis is out of scope because the
  current dataset does not carry rule MITRE metadata.

### B.4 S3 — alert volume

- **Scope:** all scored test events. ML alerts are the `alert` field at each
  condition's calibrated threshold (C1, C4), i.e. the matched 5 % benign-FP
  operating point. Rule alerts are `rule_id` matches.
- **Metrics:** pooled counts and alerts per 1,000 events; per-session median
  and IQR; per stratum.
- **Comparisons:** C4/C1 (matched-budget, the fair comparison), C4/rule, and
  C1/rule (operational, not budget-matched). Report absolute counts and
  ratios; 95 % percentile session-cluster bootstrap CIs for the ratios
  (resample sessions, sum counts, skip zero denominators, report valid
  replicates). No hypothesis test; descriptive only.

### B.5 Reporting and multiplicity

The primary decision is unchanged. Secondaries are reported regardless of
direction; their p-values are unadjusted and labelled secondary, and no alpha
spending is applied (§8). Confidence intervals are the primary uncertainty
statement. All secondaries are reported separately from the primary table and
are not used to reclassify the primary verdict.
```

---

## 4. Implementation plan (non-normative)

**File:** `analysis/secondaries.py` (new; included automatically by
`freeze_manifest.py`'s `analysis/*.py` glob).

**Inputs**

- `analysis/out/scores-<cond>-<tag>.ndjson.gz` — fields `doc_id`, `split`,
  `y`, `stratum`, `tech`, `agent`, `session_id`, `score`, `alert`.
- `analysis/out/dataset-<day>.ndjson.gz` — `doc_id`, `exec_ids`, `rule_id`,
  `rule_level`, `status`, `session_id`, `stratum`.
- `labels/executions.jsonl` — `exec_id`, `host`, `start_utc`, `end_utc`,
  `technique`, `capture_verified`.
- `labels/collections.jsonl` — session `regime`, `qc.measured_eps`, week/note.

**CLI (proposed)**

```bash
PY=~/.venvs/vsct-analysis/bin/python
$PY analysis/secondaries.py \
    --base analysis/out/scores-C1-test.ndjson.gz \
    --treat analysis/out/scores-C4-test.ndjson.gz \
    --split test --name C4-vs-C1-test \
    --bootstrap 10000 --seed 20261020 \
    --out analysis/out/stats-secondaries-C4-vs-C1-test.json
```

Optional: `--rule-level-min 3` for the severity sensitivity; `--md` to write
the table file. Defaults: any `rule_id` match; 10,000 replicates; seed
`20261020`.

**Steps**

1. Load the score exports and the dataset; join on `doc_id`; verify 1:1,
   identical `y`/`stratum`/`tech`/`session_id`; abort on mismatch.
2. Build the test execution set from `labels/executions.jsonl` ∩ test sessions;
   require `capture_verified`; abort if any execution has zero events.
3. For each execution, collect the distinct event ids attributed to it and the
   C1/C4/rule alert status; compute execution-level tables.
4. Compute event-level rule-only and rule-or-ML FNR on malicious test events.
5. Compute alert-volume counts/rates and cluster-bootstrap ratios.
6. Write JSON (meta: input hashes, code hash, seed, bootstrap, definitions)
   and a markdown table file.
7. Unit checks: synthetic McNemar and cluster-bootstrap vectors; assert the
   paired streams; compare dev rule-alert counts with a manual query.

**Freeze and test-week order**

- Add the file **before A6**; run it on the `w12` calibration split as a
  mechanics check (no interpretation), then freeze with the rest of the
  analysis code.
- At test time: verify `docs/analysis-code.sha256` first, then run the six
  condition runs and `secondaries.py` once on the test scores. No refit, no
  threshold change, no code edits after seeing results.

**Output tables (proposed)**

- **S1:** execution-level detection by technique and stratum — N executions,
  N sessions, C1 FNR, C4 FNR, Δ, b/c, p, 95 % CI, valid replicates.
- **S2:** rule-only and rule-or-ML FNR, event- and execution-level, overall /
  per technique / per stratum; rule-alert counts and levels.
- **S3:** rule vs C1 vs C4 alert counts and rates; per-session medians/IQR;
  ratios with 95 % CIs.
- Every table labelled **secondary/descriptive**; the primary table stays
  separate.

---

## 5. Feasibility observation (dev only — no test-week outcome)

On the current partial weeks-1–2 slice (Oct 17–18 dataset, 31 executions):
18,698 malicious events; 2,212 (11.8 %) carry a Wazuh rule alert; **all 31
execution windows contain at least one rule alert**; observed rule levels are
2–9 (all but 2 of 61,606 rule alerts are level ≥ 3). Implication: the
**event-level** rule-stage FNR is the informative end-to-end lens; the
execution-level rule-only FNR is 0 on this slice, so the execution-level
end-to-end number will be reported for completeness but may not discriminate.
The execution-level ML lens (S1) remains useful. The full A5 corpus may differ;
these are not results.

---

## 6. Timeline and sign-off

| When (EAT) | Step |
|---|---|
| 2026-10-20 | Draft circulated (this document) |
| 2026-10-27 ~21:20 | A5 window opens after batch #13; F1 code can be tested on `w12` |
| **2026-10-28 12:00** | **Sign-off deadline** (row + Appendix B + definitions) |
| 2026-10-28 16:00 | Implementation + dev mechanics check complete |
| 2026-10-28 18:00 | A6 freeze target (hard stop 20:00, before boundary batch #14 at 20:30) |
| 2026-11-04 | Test week complete; secondaries run once |

If sign-off is not possible before the freeze, the confirmatory thesis run
proceeds without F1; the execution-level/rule-stage work can only be reported
as a separately labelled exploratory addendum with a new manifest (not part of
the frozen confirmatory results). That is the fallback, not the recommendation.

**Decision — approved 2026-10-21 under delegated authority:**

- [x] Approve the §10 row and Appendix B as drafted.
- [ ] Approve with changes (attach text).
- [ ] Decline; document the refinement only (no execution-level test).

Recorded as §10 entry 5 + Appendix B (pre-registration v1.0 append, pre-test-week;
no test-week outcome data existed or was used). Supervisor unreachable until
November 2026; pre-freeze decisions delegated on 2026-10-21 ("do by yourself").
Countersignature to be appended when available.

Supervisor (countersignature, pending): ____________________  Date (EAT): __________

Analyst: ________________________________________  Date (EAT): 2026-10-21
