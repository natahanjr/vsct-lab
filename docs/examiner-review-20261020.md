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

---

## G. Chapter One — focused review (added 2026-10-20, after full §1.1 read)

### G.1 Is the proposal workable?
**Yes — with three named conditions, all of which are already in the repo's
control loop.** Evidence, not opinion:

| Workability test | Finding |
|---|---|
| Is the design executable? | **Yes** — 13/45 sessions collected, every A5 gate green, the whole analysis chain (parser → dataset → features → baseline → evaluate → calib_check → freeze_manifest) implemented and rehearsed end-to-end (25 min, estimate confirmed). |
| Are the objectives measurable? | **Yes** — one pre-specified primary endpoint, pre-registered power analysis, matched budget, identical-stream pairing. |
| Is the corpus achievable? | **Yes** — 45 rows yield 15 executions per (technique, regime) cell (≥ 12 promised); labeled corpus already 503k events / 116k malicious at 13/45 sessions (target ≥ 60k). |
| Is the timeline survivable? | **Yes, if the freeze window is protected** — collection ends 5 Nov, confirmatory analysis 5–12 Nov, writing 12–20 Nov; the pinch point is 28–29 Oct (A5 + A6 + the F1/F2 decisions), not November. |
| What could make it unworkable? | (i) the A5 generalization gate failing (X3); (ii) F2 not decided by 28 Oct 12:00; (iii) Chapter 3/4 text not amended, so the method chapter does not match the executed study (X2/X6/X7). None is a show-stopper; all three are closable inside the current window. |

### G.2 Are the objectives legitimate against the base paper and the literature?

**General objective** — *"design, implement, and evaluate a volume-adaptive ML framework that reduces false negatives for stealthy privilege escalation in Wazuh-based SOC detection without degrading false-positive performance."*
Legitimate and well-anchored: it is the direct negation of the base paper's self-reported regression (FN 4 %→7 %; 73 % priv-esc; 68 % low-volume), and "without degrading FP performance" operationalises the matched-budget design. **One edit:** add the per-stratum qualifier (see G.3(d)).

**Specific objectives**

| # | Objective | Legitimacy | Condition |
|---|---|---|---|
| 1 | Replicate & characterize: RF + static features + global threshold; per-regime priv-esc FNR; ≥ 12 execs per technique per regime; ≥ 60k labeled events | **Legitimate.** Method (not numbers) replication is the right call given the baseline dataset is unavailable (§3.1's replication policy). All quantities are met by the executed plan (15 execs/cell; 503k events). | Wording: the objective frames two regimes (low/high) while the design has three strata (low/moderate/high) — state that the *primary contrast* is low vs high while moderate is collected and reported. |
| 2 | Design, implement, integrate: temporal/behavioral features + VSCT as an open-source component **integrated into the Wazuh alert pipeline** (ingestion → scoring → calibrated decision → enriched alert) | **Legitimate in method, conditional in delivery.** The method is named, formally specified and grounded (conformal risk control, SDT, base-rate asymmetry). The *integration* clause is unbuilt. | **This objective's wording must follow the F2 decision.** Under Option A it becomes "…as a documented reference implementation with a specified integration architecture and deployment guide"; under Option B "…integrated on one technique path, demonstrated end-to-end". As written today it promises what `pipeline/` does not contain. |
| 3 | Evaluate effectiveness: identical held-out stream, matched 5 % budget, **≥ 50 % relative reduction** in low-volume priv-esc FNR (primary), high-volume effect characterized, one-sided McNemar/permutation α = 0.05, 95 % bootstrap CIs | **Legitimate to pre-specify; the target's achievability is the open question.** The 50 % figure is the effect size the prospective power analysis (Appendix A) is built around (N ≈ 90–440 labeled low-volume events at 80 % power), so it is internally coherent. But it currently has **no empirical anchor** — the dev smoke is adverse for the temporal model (X3) and the budget-matching granularity is unpinned (X4). | Keep the target; make the A5 build an explicit **go/no-go checkpoint** on it; pre-commit in §1.5 to honest reporting of a null or partial result. |
| 4 | Verify operational feasibility & translate: p95 < 100 ms, ≥ 500 eps, overhead, deployment & integration guide | **Legitimate and well-matched to the replicated work's published envelope** (their RF: 45 ms; 500 eps linear). Deliverable depends on F2 (F3 is post-freeze by design). | None beyond the F2 dependency. |

**Conclusion on the objectives:** all four are literature-anchored, measurable and
executable; exactly one clause (objective 2's "integrated") is contingent on a
pending decision, and one target (objective 3's ≥ 50 %) needs an empirical
anchor before the freeze. Nothing here requires re-designing the study.

### G.3 Chapter One — what works, and the seven edits I would require

**What works (an examiner's positives)**
1. **The pivot paragraph in §1.1 is the strongest sentence in the thesis.** It credits the prior work fully (97.2 % accuracy, 78 % FP reduction, sub-100 ms) and then uses that same work's self-reported regression as the point of departure. Turning prior work into a research problem *without* strawmanning it is the mark of a mature proposal.
2. **The three deficiencies are mechanism-level and each maps to a design element** (stateless features → temporal/behavioral set; uncalibrated global thresholds → VSCT; unverified mitigations → pre-registered confirmatory protocol). Problem→method traceability is complete; no part of Chapter Three is unmotivated.
3. **The theoretical framework is load-bearing, not decorative** — SDT supplies the threshold-placement problem, the base-rate fallacy supplies why accuracy misleads and why error costs must be asymmetric, drift theory supplies the holdout design, ATT&CK supplies the technique set and ground truth.
4. **The gap is scoped against the conformal-security literature, not just against SIEM work** ("network-flow alert triage… graph anomaly detection… but none of this work operates on host-based SIEM telemetry, targets stealthy privilege escalation, or calibrates per event-volume stratum"). That clause pre-empts the most likely "hasn't this been done?" objection.
5. **The numbers quoted from the base paper are exactly right** (verified line-by-line against the source) — an examiner who checks citations will find nothing misquoted.
6. EDU/national-defence framing gives real stakes and a real deployment target.

**Required edits**
- **(a) [Most important] Fix the causal story in §1.1/§1.2: volume vs. stealth.** §1.1 says the study "investigates why stealthy privilege escalation evades ML-enhanced Wazuh detection, **particularly when event volume is low**", but of the three deficiencies only *uncalibrated thresholds* is volume-specific; *stateless representation* is not. The defence (and the fix) is the **interaction**: in a quiet period a stealthy chain emits few correlated events, so a stateless, event-wise representation has almost nothing to correlate — low volume amplifies the statelessness failure. Add 2–3 sentences to §1.1 (or §1.2's first deficiency) making that explicit. Without it, a reviewer can legitimately ask which axis is the real driver.
- **(b) Tighten the "no method" claim in §1.2.** Because the same paragraph names conformal risk control, the defensible formulation is: *"no method calibrated per event-volume stratum, on host-based SIEM telemetry, for stealthy privilege escalation, has been validated at a matched false-positive budget."* The current "no method validated for this setting" is looser than the surrounding precision.
- **(c) Add one base-rate sentence in §1.2.** In the low-volume regime the *base rate* of malicious activity differs from the aggregate stream, so a threshold calibrated on the pooled distribution is mis-set twice over (score shift **and** prior shift). This is the theoretical justification for VSCT and it is currently implicit.
- **(d) §1.3.1: add the per-stratum qualifier** — "…without degrading their false-positive performance **at a matched per-stratum false-positive budget**" (aligns with X4 and with §3.8's "achieved per-stratum rates reported separately").
- **(e) §1.5: pre-commit to honest reporting.** Add: *"if the pre-registered primary target is not met, the study reports the measured effect with its confidence interval — including a null result — together with the per-stratum false-positive allocation finding."* This protects the candidate in the defense and is honest; it also pre-empts "the candidate had no plan for a null".
- **(f) §1.6: declare two more delimitations** — Windows endpoints are low+moderate only (no high stratum: ingest ceiling), and Sysmon is not deployed (channels: Security/System + PowerShell 4104 + OpenSSH). Candidates who declare their own boundaries early are rewarded; the same facts buried in D2 look like concealment.
- **(g) Reference-list hygiene:** ensure both Chamkar et al. entries (2024 SOC best-practice paper; 2025 Wazuh-ML paper) are present and distinguishable — §1.1 cites both, so the list must contain both.

**Chapter One exam questions it should be ready for**
1. "Which is the real driver — low volume, or stealth?" → (a).
2. "Conformal risk control already exists in security. What is left for host telemetry?" → §1.2's "adjacent" clause; per-stratum + host telemetry + priv-esc + validated.
3. "Your baseline hits the aggregate 5 % budget while alerting on ~50 % of quiet-period benign events. Is that a fair comparison?" → X4 (per-stratum-matched secondary + the allocation finding as a first-class result).
4. "Why should we believe ≥ 50 % is achievable?" → prospective power analysis + the A5 go/no-go + honest reporting (e).
5. "If the framework does not beat the baseline, what have we learned?" → the per-stratum allocation finding, the characterized failure mode (RQ1), the labelled release.

### G.4 Chapter One — revised mark
**A− → A− with the seven edits (a)–(g) incorporated.** No structural change to
Chapter One is required: its architecture (context → mechanism-level
deficiencies → theoretical lenses → gap → objectives → RQs/H → significance →
expected outcome → delimitation) is correct, and the problem statement is
specific, sourced and falsifiable. The single most valuable addition is (a),
which closes the only genuine logical seam in the chapter.

---

## H. Closure status (updated 2026-10-20, after the parallel analysis session's
## §10 append and the thesis-document revision)

Three findings from this review were **closed the same day** by the analysis
session, in code, in the hash-chained pre-registration, and in the thesis
document itself. Recording them so the review is not read as an open list:

| Finding | Closed by | Evidence |
|---|---|---|
| **X1 — unit-of-analysis contradiction** (thesis §3.8 vs pre-reg §8) | Pre-registration §10 entry (2026-10-20): the **event-level** exact McNemar remains the primary; the execution-level paired test and execution-clustered bootstrap CI are supplied as **pre-specified secondaries** — "this entry reconciles the two documents without changing the primary test". The thesis document was revised the same day to state the event-level primary with the *reason* (an execution's labeled footprint varies by two orders of magnitude, ~6–10 / ~30+ / ~300–400 events across techniques, so an execution-level primary would be dominated by the largest cell) and to report the two additional lenses on the same frozen stream. | pre-reg §10 (hash chain updated) · `analysis/evaluate.py` report keys `execution_level`, `cluster_robust_primary` · thesis §3.8 revised in the live document (245 paragraphs, 2026-10-20 13:10) |
| **X3 — temporal model does not transfer across sessions** (train FNR 0.007 vs held-out 0.891) | Diagnosed as a **session-fingerprint feature**: the continuous hour-of-day encoding let the ensemble separate training sessions perfectly and transfer nothing (measured on the week-1 training/calibration corpus: static + hour-of-day → train 0.0000 / held-out 0.8836, gap +0.88; static only → +0.09; static + behavioural groups → 0.7460 / **0.8384**). Fixed by **step3-v1 → step3-v2** (coarse four-level day-part replaces continuous hour) plus a new **session-grouped feature-admission screen** (`analysis/feature_admission.py`) that rejects any group which lowers only training FNR and is an A6 freeze gate. | pre-reg §10 entries 2–4 · commits `2a40487` (step3-v2 + screen) and `57fd12a` (evaluate.py secondaries) · `docs/analysis-schema.md` §Step 3 · `docs/limitations-inventory.md` |
| **X4 — budget matching granularity** (baseline at 49.9 % FP in the low stratum vs VSCT 4.9 %, both meeting the aggregate 5 %) | Pre-registration §10 entry 1: the **aggregate reading stays primary** (as the proposal §3.8 states) and a **per-stratum-matched reading is a mandatory co-reported secondary** (baseline re-derived at the global threshold honouring the per-stratum ceiling, computed from calibration-split benign events only — no test-stream tuning). The per-stratum allocation profile is promoted to a **first-class reported result**: the global baseline reaches the aggregate budget by placing ≈ 50 % of its error budget in the low-volume stratum (the alert-fatigue pattern the study targets), whereas the stratified method holds every stratum at the ceiling. | pre-reg §10 entry 1 · `analysis/evaluate.py --budget {aggregate, matched}` · deviation-table row 15 |
| **X2 — Chapter 3 describes a system not built** | **Partly closed** in the live thesis document (2026-10-20): §3.5's static feature set now names the implemented rule identifiers/groups and the deliberate exclusion of time-of-day; §3.8 states the event-level primary with the two additional lenses; §3.4.1 states the test-week execution minimum and the power handling ("any shortfall against the planned power is reported as a limitation"). **Still open:** the Caldera/ART vs custom-playbook wording (§3.3), the Sysmon wording (§1.6, §3.2), the labeling method (§3.3, §3.9's "10 % manual verification"), the live microservice (§3.7 — pending the F2 decision), and the MAPIE/crepes library statement (§3.8). | thesis document (live) vs deviation-table rows 5–7 |
| **X5 — calibration sufficiency** | **Open, and now more precisely framed**: the rehearsal's finding stands (the `last-per-cell` rule skips singleton cells, so the high stratum receives no calibration point until rows 24–26 land). The A5 gate must therefore verify per-stratum calibration **quality**, not only the ≥ 40 count, and record the per-cell census. | `docs/a5-rehearsal-20261020.md` §3 · `docs/a5-a6-runsheet.md` §2.1 |

**Chapter One:** the seven recommended edits (a)–(g) have been applied to the
live thesis document (2026-10-20), together with the user's own additional
revisions (the edit-by-edit record was folded into the analysis session's
audit trail and the document itself; the standalone paste-ready sheet was
withdrawn as redundant). The
reference list was verified against the primary sources and three corrections
were made (Delvin & Rojali pages 542–563 → **243–258**; DOIs added for both
Chamkar entries and Delvin; Bai et al. now cites the peer-reviewed IEEE ISI
version alongside the arXiv preprint). The document is now consistent with the
pre-registration on the unit of analysis, and the *pending* items are F2
(integration scope) and the residual Chapter 3 wording.
