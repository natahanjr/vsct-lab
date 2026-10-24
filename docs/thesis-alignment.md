# Thesis alignment review — objective · gap · contributions

**Status:** prepared 2026-10-19 (analysis session); re-based the same day on
the final thesis document. Defense-ready mapping of the thesis *"Reducing
False Negatives in Wazuh-Based Threat Detection: A Volume-Adaptive Machine
Learning Framework for Stealthy Privilege Escalation Attacks"* (candidate:
Zekarias Nigusu; supervisor: [name withheld]) against the frozen
pre-registration and the current repo state. **Update at A6 (freeze) and
after C2 (results).** Feeds: D1 (method chapter, deviation table) and D2
(limitations).

**Parity check.** The thesis body was diffed against the earlier proposal
export (2026-10-17): identical substance, plus proper front matter (title
page, approval sheet, TOC, list of tables/abbreviations, keywords), section
renumbering (RQ/H → §1.3.3; significance → §1.4; expected outcome → §1.5;
delimitation → §1.6), the new **Table 1.1** (objective → method → sections),
completed APA reference metadata, and minor wording edits. Nothing in the
review below changed under the new document.

**Sources compared**

- **Thesis (authoritative):** file
  `edf_thesis_proposal/…Attacks.docx` (modified 2026-10-18; the earlier
  `proposal.docx/html/pdf` exports are retired). Section numbers below follow
  the thesis: §1.2–1.6 (problem; objectives + Table 1.1; RQ/H §1.3.3;
  significance §1.4; expected outcome §1.5; delimitation §1.6), §2.8
  (research gap), §3.1–3.10 (design, conditions, VSCT, integration,
  metrics/statistics, threats), Chapter 4.
- **Repo:** `docs/pre-registration.md` v1.0 (frozen, supervisor-approved) +
  §10 log; `docs/remaining-work.md` (tracker); `docs/analysis-schema.md`;
  `collection/week-plan.tsv` (planned sessions/executions); `labels/`;
  `analysis/` tools; `docs/limitations-inventory.md`.

Legend: ✅ in place · ◐ partial / pending decision · ❌ not yet covered. The
thesis already maps each objective to its method and sections (Table 1.1,
§1.3.2); the tracker's §F items cover the parts of those methods not yet
executed.

## 1. Objective (§1.3) — scorecard

| Objective | Requirement (condensed) | Status |
|---|---|---|
| **General** | Volume-adaptive ML framework: reduce stealthy priv-esc FNs in Wazuh pipelines without degrading FP performance | Built + dev-validated; confirmatory run pending test week (28 Oct–4 Nov). Gating discipline in place (pre-reg frozen, scored-once, A6 freeze upcoming) |
| **SO1** Replicate & characterize | RF/static/global baseline; FNR low vs high; ≥ 12 executions per technique per regime; ≥ 60,000 labeled events | ✅ Method implemented (C1) + cross-verified. Sizing **above** target: 15 executions planned per technique×regime (11 cells; ~165 total vs ~100 target; T1548.002 low K=1 as documented). Corpus target already exceeded on week-1 slices (~70k scored events, harness check). Characterization numbers pending frozen runs |
| **SO2** Design, implement, integrate | Temporal/behavioral features + VSCT, **integrated into the Wazuh alert pipeline** (ingestion → scoring → calibrated decision → enriched alert) | ◐ Features + VSCT fully built/documented/freeze-ready; **live integration not built** (thesis §3.7: broker + microservice + API write-back; `pipeline/` empty) — see F2 |
| **SO3** Evaluate | C4 vs C1 on identical held-out stream, matched 5% FP; ≥ 50% relative low-volume FNR reduction; per-technique; one-sided McNemar/permutation α=0.05 + 95% bootstrap CIs | ✅ Machinery + frozen protocol in place; test-week run pending (C1). **Level refinement:** thesis tests at *execution* level with cluster-robust CIs (event-level descriptive); pre-reg §8 froze the *event-level* test (supervisor-approved) — reconcile via F1 |
| **SO4** Feasibility & translate | Latency p95 < 100 ms, ≥ 500 events/s, resource overhead; deployment & integration guide for resource-constrained SOCs | ❌ Not measured/written; pre-reg §8's `Operational` bullet carries the acceptance targets (thesis §1.3.2/§3.8) — see F3 |

Measured strata are consistent with the thesis's bands: low < 2 eps
(measured ≈ 1.2–1.6), moderate 2–50 (≈ 23), high 50–150 (≈ 136; Windows
capped at moderate by the ingest ceiling, documented).

## 2. Research gap (§2.8) — how the work addresses it

Gap sentence: *"no existing framework reduces false positives in Wazuh-based
detection while simultaneously achieving — with statistical rigor and
per-stratum calibration — a validated reduction of the false-negative rate
for stealthy, multi-stage privilege escalation attacks across low- and
high-volume event regimes and under distribution drift."*

- **Per-stratum calibrated FN control on host SIEM telemetry** ✅ — VSCT
  implemented exactly as specified (Mondrian split conformal, benign-only
  quantiles per §10 entry 1, N_min = 40 pooled shrink + flag, strict `>`).
  The gap notes that adjacent conformal-security work covers network flows /
  graphs only — our positioning claim holds, unchanged by anything built
  since thesis approval.
- **Statistical rigor** ✅ — pre-registration + hash chain, paired
  identical-stream design, exact tests, prospective power analysis
  (Appendix A), determinism audit (byte-identical exports), deviation log.
  Exceeds the practice criticized by Arp et al. (2022), cited by the gap.
- **Stealthy priv-esc** ◐ — four techniques with the single-command stealth
  profile; "multi-stage" is bounded by the thesis's own delimitation
  ("stealthy privilege escalation and its immediate chain (initial access
  through privilege transition)", §1.6). Keep thesis wording at
  technique-level + immediate chain.
- **Low/high regimes** ◐ — three measured strata; Windows has no high
  stratum (ingest ceiling) and T1548.002 covers low+moderate only
  (documented limitation; high-regime claims rest on the three Linux
  techniques).
- **Under drift** ✅ (consistent) — §3.8 *"Drift robustness check"*: the
  temporally ordered holdout (weeks 1–2 → week 3) is exactly the thesis's
  *initial* robustness measurement; full online drift-adaptive recalibration
  is out of scope (future work).
- **"Reduces false positives"** ◐ (by design) — the design *matches* the 5%
  budget rather than re-demonstrating rule-layer FP reduction; consistent
  with the thesis's matched-budget policy (§3.8). Frame the FP premise as
  motivation, not a claimed result.

**Verdict:** the work sits directly in the claimed gap; nothing contradicts
it. Unproven clauses = the confirmatory numbers (test week) plus the SO2/SO4
deliverables tracked in F.

## 3. Contributions and expected outcomes (§1.4, §1.5) — status

| # | Contribution / expected outcome | Status |
|---|---|---|
| 1 | Replication + rigorous statistical characterization of the FN failure mode | Harness done (+ cross-verified); numbers pending C1 |
| 2 | Named method: VSCT + temporal/behavioral features (combination "not yet reported for open-source SIEM detection") | Implemented + documented (schema §Step 4; D1 §3.9); awaiting confirmatory result |
| 3 | Evaluation practices (matched error budgets, per-technique analysis, significance testing, power) | In place — pre-reg v1.0 + Appendix A + exact tests; strongest existing asset |
| 4 | Framework **integrated** into the Wazuh alert pipeline | ❌ F2 (thesis §3.7 method cell of Table 1.1) |
| 5 | Operational feasibility evidence (latency/throughput/overhead) + deployment guide | ❌ F3 (Table 1.1 SO4 cell) |
| 6 | Named method + reference implementation + testbed automation + labeled evaluation data (subject to institutional constraints) + documentation, designed to be shareable (§1.4) | Artifacts exist in-repo; release gated by the local-only decision (E4) until publication (DOI/archiving optional post-thesis) — F5 |
| 7 | ≥ 1 peer-reviewed publication + EDU recommendation report | Post-thesis — F6 |

## 4. Deviations to document (deviation table seed for D1/D2)

1. **Primary test level** — thesis §3.8/Table 3.2: the single primary
   endpoint (pooled low-volume ML-layer FNR at the matched **aggregate**
   budget) is
   "tested at the execution level with a one-sided paired test
   (McNemar/permutation at α = 0.05) and a cluster-robust bootstrap for
   confidence intervals; event-level results are descriptive"; pre-reg v1.0
   §8 froze the *event-level* exact McNemar (approved as-is). **Resolved
   2026-10-20 (pre-registration §10 entry 4):** the event-level exact
   McNemar remains the **primary** (it is the supervisor-approved v1.0 test
   and the statistically appropriate unit given the two-orders-of-magnitude
   spread in per-execution event footprints), while the execution-level
   paired test and the execution-clustered bootstrap are reported as the
   **secondary** lens named in thesis §3.8. Both are implemented in
   `analysis/evaluate.py` (`execution_level`, `cluster_robust_primary`), and
   the thesis text and Table 3.2 were corrected to state the arrangement
   explicitly. No change to the primary endpoint.
2. **False-positive budget of the primary endpoint** — **NEW, 2026-10-20
   (pre-registration §10 entry 2).** Thesis §3.8 originally said the matched
   5% budget "is enforced at the aggregate stream level", but the two arms
   are constrained asymmetrically: VSCT's per-stratum conformal construction
   enforces ≤ 5% FP *in every stratum by construction*, while the
   global-threshold baseline is constrained only in aggregate and may place
   its whole error budget in one stratum. On the week-1 dev corpus the
   global threshold reached a **49.9%** benign FP rate in the low stratum at
   the 5% aggregate budget (and 1.05% in the moderate stratum), so the
   original wording measured error-budget *allocation*, not detection, and
   returned Δ = −0.494. **Amended (pre-test-week, no test-week data existed
   or was used):** the **pre-registered primary endpoint is unchanged** — it
   continues to read Δ at the matched **aggregate** 5% budget (each arm at
   the operating point it was calibrated to) — and the
   **per-stratum-matched reading** is added as a **mandatory co-reported
   secondary**: the baseline re-derived at the single global threshold that
   honours the per-stratum ceiling in every stratum, computed from the
   calibration split's benign events only. Both readings are always computed
   and reported for every condition (`evaluate.py --budget aggregate|matched`,
   default `aggregate`), with each condition's per-stratum FP rates. The
   decision rule (Δ ≥ 50%, p < 0.05) is unchanged. **Thesis §3.8, §1.3.2
   and Table 3.2 updated accordingly; supervisor sign-off outstanding (F7).**
3. **Session-fingerprint feature in the temporal set** — **NEW, 2026-10-20
   (pre-registration §10 entry 3).** The step3-v1 continuous hour-of-day
   encoding identified the collection session rather than the behaviour
   (measured session-grouped screen: train FNR 0.0000, held-out FNR 0.8836,
   gap +0.88, versus +0.09 for the static set), producing an optimistic
   training fit and masking the behavioural features' true held-out
   contribution. Removed in step3-v2 and replaced by a coarse four-level
   day-part. `analysis/feature_admission.py` is the standing guard (session-
   grouped admission screen, exits non-zero if a rejected group is still
   active) and is a freeze gate. **Thesis §3.5 updated** to state the
   feature-resolution restriction and the screen.
4. **End-to-end FNR (rule-stage misses) and alert-volume reduction vs
   rule-based Wazuh** (thesis §3.8/Table 3.2) — **implemented 2026-10-20**
   (score exports now carry `exec_id` and `rule_level`;
   `evaluate.py` emits `end_to_end` and `alert_volume`). Compute from the
   frozen streams at C1.
5. **Live Wazuh integration** (thesis §3.7: broker → Python microservice →
   API write-back with ATT&CK annotations) — not built; decide minimal demo
   vs descope with supervisor (F2).
6. **Attack emulation tooling** — custom ATT&CK playbooks (`attacks/`,
   documented, stealth-profile optimized, instrumented) instead of
   Caldera/Atomic Red Team (thesis §3.2 attack-runner description; §3.9
   internal-validity mitigation wording).
7. **Windows telemetry without Sysmon** — channels = Security/System +
   PowerShell 4104 + OpenSSH (`vms/win-setup.ps1` notes Sysmon as
   *optional*); thesis §1.6, §3.2 and Appendix C assume Sysmon
   process/token events.
8. **Labeling method** — orchestrator-stamped execution windows with
   archive marker verification (`capture_verified`, verified end-to-end per
   execution) instead of process-lineage-first association + 10% manual
   sample (thesis §3.3). Trade-off: strong capture verification; no
   lineage-level precision claim.
9. **Operational metrics** unmeasured (pre-reg §8 acceptance: p95 < 100 ms,
   ≥ 500 eps; detection and write-back path measured separately) — F3.
10. **External validation (AIT logs)** likely omitted — report as limitation
    + future work (thesis §3.4/§3.9 explicitly allow this).
11. **Scope wording** — benign scope = in-session events only
    (idle-period benign excluded; pre-freeze decision, no §10 entry, D2
    note); align D1/D2 corpus wording with the thesis's "stratified benign
    samples" phrasing. Windows low+medium only / K=1 (documented).
12. **Positioning claim** (gap "as of October 2026") — keep the exact gap
    sentence for the intro/abstract; re-check literature-horizon wording at
    writing time.
13. **Reference-list metadata** — corrected 2026-10-20 in the thesis
    document: Pomsathit (2025) pages 212973–212982 (+ DOI), Delvin &
    Rojali (2025) pages 243–258 (+ DOI), Bai et al. (2025) published IEEE
    ISI version, DOIs added for both Chamkar et al. entries. All 12
    references were checked against Crossref/arXiv/Zenodo and are real.
14. **Front-matter placeholder** — the approval sheet's
    "Master of Science in [Program Name]" conflicted with the title page's
    "Master of Technology in Cybersecurity"; corrected to the latter.

## 5. Research questions / hypotheses mapping

- **RQ1** (miss extent, low vs high) → C1 characterization + end-to-end
  rule-stage reporting (F1); pending frozen numbers.
- **RQ2** (temporal features + VSCT reduce FN at matched budget) → primary
  test C4 vs C1 (C1 phase); feature-vs-learner isolations via C4↔C2 and
  C3↔C5 (secondaries).
- **RQ3** (operational constraints + calibrated control under shift) ◐ →
  later-period holdout ✅ (week-3 test); operational constraints pending F3;
  drift monitoring = future work (as the thesis allows).
- **H1** → feature-effect secondaries (C3 vs C5; C4 vs C2). **H2** →
  per-stratum achieved-FP vs τ with bootstrap CIs (already in reports);
  cross-regime comparison descriptive. **H3** → F3.

## 6. Open decisions and priority actions

| Priority | Action | Deadline |
|---|---|---|
| P1 | **F1** — decide + prepare the §3.8 secondaries reconciliation (execution-level + cluster-robust; end-to-end FNR; alert-volume) | **before A6 freeze** (~Oct 25) |
| P2 | **F2** — supervisor decision: build minimal integration demo vs descope (offline reference impl + integration guide) | A5/A6 window |
| P3 | **F3** — schedule post-freeze feasibility benchmark (scoring path; write-back if built) + deployment guide | after C1 |
| P4 | **F4** — draft the deviation table (this document §4) | before C2 write-up |
| P5 | **F5/F6** — release + publication plan | post-thesis (E4 gate) |

**Bottom line.** The confirmatory core (SO1/SO3, RQ1/RQ2, contributions 1–3)
is fully instrumented, pre-registered, and on schedule; sizing exceeds the
thesis's targets. The thesis obligations still open — live integration
(SO2 → F2), operational feasibility + guide (SO4 → F3), and the
execution-level/end-to-end secondary lens (F1) — are tracked in
`remaining-work.md` §F; none touch the primary endpoint.
