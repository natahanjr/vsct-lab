# Mock examiner's review — VSCT thesis (2026-10-20)

**Examiner role:** external examiner, Chapter 1–4 + confirmatory design.
**Materials examined:** the approved thesis document (2026-10-18, `~/edf_thesis_proposal/…Attacks.docx`), `docs/pre-registration.md` v1.0 (hash-chained), `docs/analysis-schema.md`, `docs/thesis-alignment.md`, `docs/limitations-inventory.md`, `docs/remaining-work.md`, the repository state (`labels/`, `analysis/`, `collection/`), the executed-collection record through 2026-10-20, and the primary source Chamkar et al. (2025), *J. Cyb. Priv.* 5(2), 34.

**Verdict: PASS — conditional** on three items closed before the A6 freeze
(the F1 unit-of-analysis reconciliation, the F2 scope decision, and the
Chapter 3 alignment to the executed study) and on the A5 gate proposed in
X5 below. The design is strong, the pre-registration is exemplary, and the
confirmatory discipline is better than most published SIEM-ML work. The
concerns are concentrated in *document alignment* and in *one scientific risk
that is visible in the dev data and must be closed before freezing*.

---

## A. Scorecard

| Chapter / component | Mark | Comment |
|---|---|---|
| Ch. 1 — problem, objectives, RQs/H | **A** | Problem is quantified and evidenced from a named prior work; objectives are testable and matched to methods (Table 1.1); RQ1–RQ3 and H1–H3 are coherent. |
| Ch. 2 — literature review & gap | **A−** | Genuinely strong: the gap is a *conjunction* over six properties, each traced to a specific deficiency of the state of the art. One small risk: the gap sentence must keep its "while simultaneously achieving" qualifier (see X1 note). |
| Ch. 3.1–3.4 — design, testbed, labeling, sampling | **B+** | Design is excellent (DSR, replication-then-intervention, deliberately controlled volume as a factor, imbalance retained). **But §3.2–§3.4 describe a system that was not built** (X2). |
| Ch. 3.5–3.6 — features & VSCT | **A−** | VSCT is formally specified, asymmetric, with hierarchical small-stratum handling and an explicit statement of what is and is not guaranteed. Needs the calibration-sufficiency claim tightened (X5). |
| Ch. 3.7 — integration | **C+** | Design is credible and mirrors the baseline's integration pattern, but **not implemented**; currently reads as description of a built system. Must be reframed per the F2 decision (X2). |
| Ch. 3.8 — metrics & statistics | **B** | Metric table is excellent; but the **unit of analysis contradicts the pre-registration** (X1), and the primary endpoint's budget-matching granularity is not pinned (X4). |
| Ch. 3.9–3.10 — validity & ethics | **A−** | Four validity classes addressed with concrete mitigations; ethics appropriate (isolated lab, no human data, responsible disclosure). |
| Ch. 4 — work & budget plan | **C+** | Plan is stale relative to the executed schedule (X7). |
| Pre-registration & confirmatory governance | **A+** | Hash-chained, append-only deviation log, calibration pinned by ids, determinism audit, identical-stream pairing, prospective power analysis. This is the strongest part of the project and it is what makes the rest credible. |
| **Overall** | **B+/A−** | *Pass with revisions*, subject to the conditions in §H. |

---

## B. Strengths (an examiner would record these as positives)

1. **The gap is precise and falsifiable.** "No existing framework reduces false positives in Wazuh-based detection **while simultaneously** achieving — with statistical rigor and per-stratum calibration — a validated reduction of the false-negative rate for stealthy priv-esc across low/high volume regimes and under drift." The six-part conjunction is what makes the claim defensible; a reviewer cannot collapse it into "ML in Wazuh" (§1.2 is explicit that the motivating work *documents* the failure it names).
2. **The problem statement names the failure of the motivating prior work in its own numbers** (FP −78 %, FN 4 %→7 %, 73 % of misses priv-esc, 68 % low-volume) and converts each into a testable deficiency: stateless features, uncalibrated global thresholds, asserted-but-unverified mitigations. This is a genuine advance over the literature, not a re-run of it.
3. **The pre-registration is a model for the field.** Hash chain, append-only §10, frozen calibration slice pinned by explicit ids (with the leakage warning), deterministic exports (RF/IF pinned to `n_jobs=1`), identical-stream paired evaluation, test week scored once.
4. **Volume as a manipulated factor, not an observed covariate**, with imbalance deliberately retained rather than resampled away — a defensible position, argued from the literature.
5. **Asymmetric error control is stated correctly**: the *certified* quantity is the FP ceiling; the FN rate is the optimization target and the evaluation endpoint, "not a formal distribution-free guarantee." This is exactly the honesty an examiner looks for.
6. **Sampling is adequate and pre-computable**: 45 fixed sessions yield 15 executions per (technique, regime) cell — 11 cells, 165 executions — satisfying §3.4.1's "≥ 12 per technique per regime" with margin. *Verified against the plan.*
7. **The primary pool is balanced, not dominated by one technique.** Measured on the 4-day corpus: 2,747 labeled low-volume malicious events split 28 % / 26 % / 24 % / 22 % across T1548.002 / T1548.003 / T1068 / T1078. This forecloses the obvious objection that the headline number is one technique's churn.
8. **The reference machine matches §3.2** (8 cores, 23 GB RAM, i5-1155G7) — the feasibility claim is anchored to real hardware, and the operational targets (p95 < 100 ms, ≥ 500 eps) coincide with the published envelope of the work being replicated.

---

## C. Critical findings (must be closed before submission)

### X1 — The thesis and the pre-registration disagree on the unit of analysis (High)
- **Thesis §3.8 (Table 3.2, "Statistics"):** *"Execution-level McNemar/permutation tests for paired detection outcomes (events within an execution are not independent; **event-level results are descriptive**); cluster-robust bootstrap 95 % CIs."* And: *"the single primary endpoint is the pooled low-volume ML-layer false-negative rate … tested **at the execution level** with a one-sided paired test."*
- **Pre-registration §8 (approved and hash-chained):** the primary is the **event-level** exact McNemar; event-level bootstrap CI.

Both documents are dated 2026-10-18, so neither supersedes the other, and the thesis asserts that the pre-registration *is* the authoritative analysis plan. An examiner who reads both will ask which is it — this is a governance credibility issue, not a wording nit. The F1 plan (drafted 2026-10-20, `docs/f1-secondaries-plan.md`) already contains the correct resolution: **keep the pre-registered event-level primary, add the thesis-aligned execution-level paired test with cluster-robust bootstrap CIs as a pre-specified secondary** (pre-reg §10 append + Appendix B definitions). It also *should* note that the thesis §3.8 sentence "event-level results are descriptive" is superseded in that direction. Sign it and append **before** the A6 freeze; never after.

### X2 — Chapter 3 describes a system that was not built (High)
Five divergences between the approved text and the executed study:

| Thesis text | Executed study | Status |
|---|---|---|
| §3.2, §3.3: "Caldera/Atomic Red Team playbooks", "Metasploit/initial-access steps" | custom instrumented ATT&CK playbooks (`attacks/`) | deviation table row 5 — **must be reflected in §3.3** with the stealth-profile rationale |
| §3.2, §1.6: Windows endpoints "each instrumented with **Sysmon**"; scope "Windows Event Logs with Sysmon" | Security/System + PowerShell 4104 + OpenSSH; **no Sysmon** | deviation row 6 — **two places** in the thesis need amending (§1.6 and §3.2) |
| §3.3: "primary association uses **process-lineage matching** … time-window correlation only as a fallback" | orchestrator-stamped execution windows + per-execution marker verification | deviation row 7 (stronger capture verification, no lineage-precision claim) — §3.3 must be rewritten, and §3.9's "10 % manual verification" mitigation must be replaced by per-execution verification |
| §3.7: live microservice (Filebeat → broker → Python service → Wazuh API write-back) | **not built**; `pipeline/` empty | deviation row 3 / F2 — §3.7 must be reframed as *specified* + *reference implementation offline* (Option A) or *demonstrated on one path* (Option B), per the decision |
| §3.8: "MAPIE/crepes for conformal calibration" | conformal thresholds implemented directly in `analysis/baseline.py` (benign-only quantiles, N_min = 40, strict `>`) | **not yet in the deviation table** — either implement with those libraries or state the direct implementation and cite the formula instead |

An examiner's standard: *the method chapter must describe the method that was executed.* Rows 5–7 of the deviation table already make the honest position available; the remaining work is editing the thesis text to match, and adding a row for the library point.

### X3 — The dev evidence shows the temporal model generalizes worse than the baseline across sessions (High, scientific)
From the dev reports (`analysis/out/C1-verify.report.json`, `C4-verify.report.json`, calib split = held out from training):

| | train-split FNR | calib-split FNR (out-of-sample) | gap |
|---|---|---|---|
| C1 (static + global) | 0.782 | 0.883 | 0.10 |
| **C4 (temporal + VSCT)** | **0.007** | **0.891** | **0.88** |

C4's in-sample FNR of 0.7 % against 89 % out-of-sample is a **session-fingerprint memorization signature** (the parallel analysis session's temporal-group ablation is chasing exactly this). This is the real risk to the primary endpoint: conformal calibration can bound the false-positive side, but it cannot rescue a detector that does not transfer to unseen sessions — and the test week is unseen by construction. *Mitigating evidence:* the dev corpus's calibration slice was **one session** (the `last-per-cell` rule skipped singleton cells), so the comparison is degenerate; the A5 build with 11 calibration sessions should be far healthier. **Required action:** make the A5 build's §2.2 include a *generalization gate* (C4 calib-split FNR per stratum, and the train↔calib gap) and, if the gap persists, escalate as a method decision **before** the freeze.

### X4 — The primary endpoint's budget-matching granularity is not pinned (High, method)
The matched budget is enforced at the **aggregate** level (thesis §3.8), while the primary endpoint is the **low-volume** FNR — and the dev data shows the two conditions are *not* at the same operating point inside the stratum where the endpoint lives:

| Dev calib split, low stratum | achieved FP rate | FNR |
|---|---|---|
| C1 (global threshold) | **0.499** | 0.643 |
| C4 (per-stratum threshold) | 0.049 | 0.960 |

C1 satisfies the aggregate 5 % budget by being *operationally absurd* in the low-volume stratum (alerting on ~half of quiet-period benign events) and tight in the moderate stratum (1.05 %); C4 spreads the budget evenly. Aggregate-matched comparison therefore does not compare like with like where the endpoint lives, and on the dev corpus the direction of the primary result is even *opposite* to the hypothesis. Two requirements:
1. **Report the per-stratum-matched comparison** (C1 re-thresholded to 5 % inside the low stratum) as a pre-specified secondary — this is the fair "like-for-like" read and it is also the operationally meaningful one.
2. **Lead with the per-stratum allocation finding**, which is the framework's strongest and most defensible contribution: *the baseline's apparent budget compliance conceals an infeasible per-stratum allocation (≈ 50 % FP in quiet periods vs ≈ 1 % in busy ones) — exactly the alert-fatigue pattern the thesis targets.* That argument stands regardless of the direction of the aggregate endpoint.

This is the single most important thing to fix in the analysis contract, and it is a *pre-freeze* decision (the secondary must be in the pre-registration, and its implementation frozen).

### X5 — Calibration sufficiency: the "sized to guarantee" claim is not yet true (Medium-High)
§3.6 states: *"The collection protocol (Section 3.4) is sized to guarantee sufficient low-volume calibration points."* The rehearsal (2026-10-20) showed the harness's default rule `last-per-cell` **skips singleton cells**, so on the current corpus the `high` stratum receives **0** calibration points and the check FAILS; the guarantee only materialises once rows 16–28 land (load-bearing rows per stratum: low 16/17/18, moderate 20/21/22/28, high 24/25/26). Also, the dev calibration slice rested on **771** low-stratum benign points (N_min = 40 barely met), which is why the low-stratum threshold is unstable (§X3). Required: (i) state the conditionality precisely in §3.6; (ii) add to the A5 gate a **per-stratum calibration quality check** (points per stratum ≥ 40 **and** stability of the per-stratum threshold, e.g. bootstrap spread of the quantile) — not just the count; (iii) record the per-cell census in the freeze record.

### X6 — Smaller textual/method mismatches (Medium)
- §3.9 internal-validity mitigation says "10 % manual verification"; the executed design verifies **every** execution by archive markers — replace, do not downgrade.
- §3.2 states Windows endpoints are "1–2 VMs"; the executed testbed has one (win-ep-1) with a Windows **medium** and **low** stratum only, no high stratum (already noted in the limitation inventory; state it in §3.2/§1.6 rather than leaving it implicit).
- §1.5 promises "labeled evaluation data … archived with a persistent DOI" and F6 (a peer-reviewed publication) — the release/DOI steps must appear in the work plan, not only in the tracker.

### X7 — Chapter 4's work/budget plan is stale (Low-Medium)
The plan (M1 Oct 26 … M6 Mar 27) and `PLAN.md` (W7 Dec 1–7, W8 Dec 8–14) no longer match the executed schedule: collection 20 Oct – 5 Nov, A5/A6 freeze 28–29 Oct, confirmatory analysis 5–12 Nov, writing 12–20 Nov. The revised `docs/a5-a6-runsheet.md` is the accurate plan; Chapter 4 should be re-baselined to it (and the compressed timeline, including the actual reason — the six-month window — preserved).

### X8 — External validation (Low)
The AIT stretch goal is likely to be omitted; it must appear as an explicit D2 limitation (deviation row 10 ✓) rather than as silence.

---

## D. The questions I would ask at the viva (and the answer that must be ready)

1. **"Your thesis says execution-level testing, your pre-registration says event-level. Which is the primary?"** → X1 resolution, with the §10 append and its date.
2. **"The motivating paper already reported that ML raises false negatives for low-volume priv-esc. What is genuinely new?"** → the three §1.2 deficiencies + the calibrated, stratified, validated remedy; and the measured per-stratum allocation finding (X4).
3. **"You claim 97.2 %-style ML accuracy is not comparable to your results. Why not?"** → label circularity (their labels are the rule engine's own severity); your labels are capture-verified per execution.
4. **"Your detector's in-sample FNR is 0.7 % and its out-of-sample FNR is 89 %. How can this be a confirmatory study?"** → X3: the dev calibration slice was a single session; the A5 gate will test generalization on 11 calibration sessions; if the gap persists, the method decision precedes the freeze.
5. **"C1 alerts on ~50 % of quiet-period benign events yet satisfies your 5 % budget. Is your baseline comparison fair?"** → X4: per-stratum allocation is the framework's contribution; per-stratum-matched comparison is a pre-specified secondary; the aggregate budget is the thesis's stated policy.
6. **"Where is the conformal implementation? You cite MAPIE/crepes."** → X2 last row.
7. **"Your §3.3 says lineage-first labeling and Caldera/ART; the repository says otherwise."** → X2, with the deviation table; and why (stealth profile, per-execution instrumenting).
8. **"Why no Sysmon?"** → deployment constraints; which channels carry the technique-relevant events; what is consequently not claimed.
9. **"§3.7 describes a live microservice. Does it exist?"** → F2 decision (A or B) and the exact wording that will appear.
10. **"Is your low-volume stratum representative of a real SOC, or an artefact of your load generator?"** → constructed volume regimes (a stated limitation), the benign-traffic schedule, and the operational reading of the finding.
11. **"What happens to your guarantee when the volume regime changes mid-stream?"** → the temporally held-out week-3 test, the per-stratum coverage report, and drift-adaptive recalibration as future work.
12. **"Would a SOC adopt this?"** → §1.4/§1.5 practicality, the EDU deployment guide (F3), and the honest statement that the operational envelope is inherited from the replicated work.

---

## E. Required revisions, mapped to artefacts

| # | Artefact | Action | Owner / due |
|---|---|---|---|
| 1 | `docs/pre-registration.md` §10 + Appendix B | Append the F1 entry (execution-level + rule-stage + alert-volume secondaries) and the per-stratum-matched comparison; update the hash chain | **before A6** (28 Oct) |
| 2 | Thesis §3.8 / Table 3.2 | Reconcile the unit-of-analysis language with (1) | with (1) |
| 3 | Thesis §3.2, §3.3, §1.6, §3.9 | Amend to the executed study: playbooks, Sysmon, labeling, verification protocol | before submission |
| 4 | Thesis §3.7 + `docs/deviation-table.md` row 3 | Reframe integration per the F2 decision; add the library row (MAPIE/crepes) | with F2 decision (28 Oct) |
| 5 | Thesis §3.6 | Make the calibration-sufficiency claim conditional + add the per-stratum calibration-quality gate to `docs/a5-a6-runsheet.md` §2.1 | 28 Oct |
| 6 | A5 build (§2.2) | Add the **generalization gate** (X3): C4 calib-split FNR per stratum and the train↔calib gap; escalate if it persists | 28 Oct, before freeze |
| 7 | Thesis Ch. 4 + `PLAN.md` | Re-baseline the work plan to the executed schedule | before submission |
| 8 | `docs/deviation-table.md` | Add the library row; finalise statuses after F1/F2 | with (1)/(4) |

---

## F. Verdict and conditions

**PASS**, with the following conditions, all closable before the A6 freeze on
2026-10-28 (and thus well before the test week):

1. **F1 signed and appended** to the pre-registration with the hash chain updated, and the thesis §3.8 reconciled to it (X1, X4).
2. **F2 decided** and §3.7 / deviation row 3 rewritten to the decided scope (X2).
3. **A5 gates extended** with the generalization gate (X3) and the per-stratum calibration-quality check (X5), both run **before** the freeze; a failure at either is a method decision, taken with the supervisor, not a silent pass.
4. **Chapter 3–4 aligned to the executed study** (X2, X6, X7) and the deviation table finalised (X8).

**No objection is raised to the design, the pre-registration, the testbed, the
labelling discipline, or the confirmatory protocol.** The single scientific
risk — the train→calib generalization gap of the temporal model (X3) — is
visible now, ahead of the freeze, which is exactly the position in which it
can still be managed. Closing it with the A5 gate proposed above, and reporting
the per-stratum allocation finding (X4) as a first-class result, would make
the thesis's contribution both defensible and stronger than currently written.

*Reviewer: mock examination, 2026-10-20. Based on the approved thesis document
of 2026-10-18, the hash-chained pre-registration, and the executed collection
and analysis state through 2026-10-20.*
