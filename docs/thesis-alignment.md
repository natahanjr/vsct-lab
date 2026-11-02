# Thesis alignment review — final 26-Oct-2026 proposal

**Status:** re-based **2026-10-30** on the authoritative final proposal PDF
`~/Desktop/Reducing_False_Negatives_in_Wazuh-Based_Threat_DetectionN.pdf`
(27 pages, “MSc Thesis Proposal”, dated 2026-10-26). This document supersedes
the 2026-10-19 review of the earlier 18-Oct thesis DOCX. Revised **2026-11-02**
after proposal re-submission decision: C2 now uses **static + temporal features**
(features.py step3-v2) with stratum threshold + RF; test week expanded from
9 to 15 Linux sessions (rows 31–33, 35–37, 39–41, 46–51; 45 → 75 executions).
The final PDF is narrower: **Linux only, C1–C2 (Random Forest), C2 vs C1
primary, rule-surfaced ML-layer FNR, live Wazuh integration and throughput out
of scope, H1–H2 only.** The pre-registration v1.0 §8 C4-vs-C1 text remains the
frozen v1.0 record but is superseded for the confirmatory analysis by **§10
entry 8 (2026-10-30)**. Temporal features are now part of C2 (not merely
optional C4), per the re-based design below.

**Sources compared**

- **Final proposal (authoritative):** the 26-Oct PDF above; extracted text at
  `/tmp/opencode/thesis/final_thesis.txt`.
- **Pre-registration:** `docs/pre-registration.md` v1.0 + §10 entries 1–8;
  hash chain in `docs/pre-registration.sha256`.
- **Repo:** commit after the 2026-10-30 alignment edits; Linux-only C1/C2
  reports `analysis/out/C1-linux-w12.report.json` and
  `C2-linux-w12.report.json`; test-week state `collection/state.json`.
- **Comparison:** `docs/final-proposal-comparison-20261030.md`.
- **Deviation record:** `docs/deviation-table.md` rows 3–4, 6, 9, 19–22.

Legend: ✅ in place · ◐ partial / pending · ❌ not covered / out of scope.

## 1. Objectives (§1.3 of the final proposal)

| Objective | Requirement (condensed) | Status |
|---|---|---|
| **General** | Volume-adaptive threshold calibration for ML-enhanced Wazuh; reduce stealthy priv-esc FNs without degrading FP; FP budget matched within each stratum | ✅ VSCT implemented and frozen (C2); Linux-only C1/C2 re-run before scoring |
| **SO1** Replicate & characterize | RF static + global threshold (C1); low (< 2 eps) and high (50–150 eps); ≥ 12 executions per technique–regime cell; ≥ 60,000 labelled events | ✅ C1 frozen; Linux design is 9 cells × 15 executions after the test week; **1,045,536** labelled events (228,282 malicious + 817,254 benign) |
| **SO2** Design & implement | VSCT as an **offline Python component**; live integration out of scope | ✅ `analysis/baseline.py` + `analysis/evaluate.py`; C2 = RF + static + temporal features + stratum threshold; C1 = RF + static + global threshold |
| **SO3** Evaluate | C1 vs C2 on an identical held-out stream; matched 5 % FP; one-sided exact McNemar; 95 % bootstrap CIs; execution-level secondaries; descriptive scoring latency | ✅ machinery ready; test week in progress; primary aligned to C2 vs C1 and rule-surfaced ML-layer |
| **SO4** | **Removed from the final proposal.** Only descriptive per-event scoring/thresholding latency (p50/p95) + CPU/memory remain (§3.8, Table 3.2); throughput and write-back are out of scope | ◐ F3 narrowed to the descriptive measurement |

Measured Linux strata match the final proposal: low ≈ 1.2–1.6 eps, moderate
≈ 23 eps, high ≈ 136 eps. All 9 Linux cells have low, moderate and high
coverage; Windows is out of confirmatory scope.

## 2. Research gap (§2.8) — how the work addresses it

Gap sentence: *“no existing framework reduces false positives in Wazuh-based
detection while simultaneously achieving — with statistical rigor and
per-stratum calibration — a validated reduction of the false-negative rate
for stealthy, multi-stage privilege escalation attacks across low- and
high-volume event regimes and under distribution drift.”*

- **Per-stratum calibrated FN control on host SIEM telemetry** ✅ — VSCT is
  implemented as specified (Mondrian split conformal, benign-only quantiles
  per §10 entry 1, N_min = 40 pooled shrink + flag, strict `>`).
- **Statistical rigor** ✅ — pre-registration + hash chain, paired
  identical-stream design, exact tests, prospective power analysis
  (Appendix A), determinism audit, deviation log.
- **Stealthy priv-esc** ✅ — four techniques with the single-command stealth
  profile; “multi-stage” is bounded by the final proposal's delimitation
  (“stealthy privilege escalation and its immediate chain”, §1.6).
- **Low/high regimes** ✅ — three Linux strata; the high-regime claim rests
  on the Linux techniques (all present). Windows is out of scope.
- **Under drift** ✅ — the temporally ordered holdout (weeks 1–2 → week 3) is
  the final proposal's initial robustness check; online drift-adaptive
  recalibration is out of scope (future work).
- **“Reduces false positives”** ◐ — the design *matches* the 5 % budget
  rather than re-demonstrating rule-layer FP reduction; frame the FP premise
  as motivation, not a claimed result.

## 3. Contributions and expected outcomes (§1.4, §1.5)

| # | Contribution / expected outcome | Status |
|---|---|---|
| 1 | Replication + rigorous statistical characterization of the FN failure mode | Harness done; confirmatory numbers pending test week |
| 2 | Named method: VSCT (static per-event features; temporal/behavioural set integrated in C2) | Implemented + documented; awaiting confirmatory C2 vs C1 result |
| 3 | Evaluation practices (matched error budgets, per-technique analysis, significance testing, power) | In place — pre-reg v1.0 + Appendix A + exact tests |
| 4 | **Offline reference implementation** of the calibrated scoring component | ✅ `analysis/`; live Wazuh integration is explicitly out of scope, not a missing deliverable |
| 5 | Descriptive operational evidence: scoring/thresholding p50/p95 + CPU/mem | ◐ F3 (narrowed; no throughput or write-back) |
| 6 | Named method + reference implementation + testbed automation + labelled evaluation data + documentation | Artifacts in-repo; release gated by the private-repo decision until publication (publication itself is optional in the final proposal) |
| 7 | Peer-reviewed publication + EDU recommendation report | **Optional**, not a thesis deliverable |

## 4. Confirmatory design and deviations

The confirmatory analysis is now:

- **Population:** Linux endpoints only (9 cells; Windows excluded).
- **Conditions:** C1 (RF static + global threshold) vs **C2 (RF static +
  VSCT)**. C3/C4/C5/IF are exploratory/optional; C4 vs C1 is the optional
  temporal extension.
- **Primary endpoint:** pooled low-volume **rule-surfaced ML-layer FNR**
  (`rule_level > 0`), at the matched **aggregate** 5 % false-positive budget.
- **Mandatory secondary:** per-stratum-matched reading (global baseline
  re-derived at the single threshold honouring τ_FP in every stratum, from
  calibration data only), with achieved per-stratum FPRs.
- **Statistics:** one-sided exact McNemar at event level (α = 0.05), 95 %
  bootstrap CI; execution-level and execution-clustered lenses as
  secondaries. Decision rule unchanged: Δ ≥ 50 % success, 25–50 % partial,
  p < 0.05.
- **One-shot rule:** the test week is scored once, after the Linux-only
  models and code are frozen.

Deviations are recorded in `docs/deviation-table.md` and pre-reg §10 entry 8:
primary condition C4 vs C1 → **C2 vs C1** (row 19); primary population
all-event → **rule-surfaced ML-layer** (row 20); Linux-only corpus and
Linux-only C1/C2 training/calibration (row 21); C3–C5/IF/temporal exploratory
(row 22); live integration, SO4 throughput and Windows out of scope (rows
3–4, 6, 9). The adverse C4 dev result is disclosed and retained as
exploratory. Recorded under delegated authority: **countersignature pending —
no supervisor signature is claimed.**

## 5. Research questions / hypotheses mapping

- **RQ1** (miss extent, low vs high) → C1 characterization + end-to-end
  rule-stage reporting; pending frozen test-week numbers.
- **RQ2** (calibrated thresholding reduces FN at matched budget) → **primary
  test C2 vs C1**; temporal extension C4 vs C1 is optional/exploratory;
  feature-vs-learner isolations (C4↔C2, C3↔C5) are exploratory.
- **H1** → calibration effect (C2 vs C1). **H2** → per-stratum achieved-FP vs
  τ with bootstrap CIs. **H3** was removed from the final proposal; the
  operational measurement is descriptive only.

## 6. Open actions

| Priority | Action | Deadline |
|---|---|---|
| P1 | Linux-only C1/C2 re-run + new A6 freeze manifest (code/config hashed before scoring) | before test-week scoring |
| P2 | Collect Linux rows 35–37, 39–41; build test-week dataset/features | through Mon 2 Nov |
| P3 | Score test week once: C2 vs C1 primary (rule-surfaced ML-layer; aggregate + matched), C4 vs C1 exploratory, end-to-end + execution-level secondaries | after row 41 (Tue 3 Nov night) or Wed 4 Nov before the 20:30 batch |
| P4 | F3: scoring/thresholding p50/p95 + CPU/mem, descriptive (no throughput) | post-freeze |
| P5 | Thesis Ch. 4–5, countersignature (Nov 2026), optional credential scrub/public release | Nov 2026 |

**Bottom line.** The Linux collection design matches the final proposal
exactly (27 sessions, 9 cells, 135 executions, 15 per cell, > 1 M raw events,
> 60 k labelled events, Wazuh 4.14.9, Python 3.12). The analysis is aligned to
the final proposal by §10 entry 8 and the Linux-only C1/C2 re-run; the
remaining work is test-week collection, one-shot scoring, the descriptive F3
measurement, and thesis writing.
