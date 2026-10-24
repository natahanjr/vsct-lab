# Thesis document amendments — 2026-10-20 (Chapters 1–4 + appendices)

**Document:** `~/edf_thesis_proposal/Reducing False Negatives in Wazuh-Based Threat
Detection: A Volume-Adaptive Machine Learning Framework for Stealthy Privilege
Escalation Attacks.docx` (authoritative copy cited by
`docs/thesis-alignment.md`).

**Why:** the mock examiner's review (`docs/examiner-review-20261020.md`, §C and
§G) found that parts of the approved text described a system that was not
executed. This record lists every change applied to the document so the
divergence between proposal and execution is closed in the thesis itself, not
only in the deviation table.

**Backups (rollback points):**
- `…Attacks.docx.bak-before-ch1-edits-20261020` — pristine original (Oct 18).
- `…Attacks.docx.bak-before-ch2-ch4-amendments-20261020` — the live document
  immediately before the Chapter 2–4 amendments (i.e. with the Chapter One
  edits and the user's own revisions already applied).

**Method:** run-level editing (no paragraph re-typing), so italics, bold
lead-ins, list numbering, table formatting and the table of contents are
preserved. Verified after the edit: paragraph count unchanged (245), 9 tables
unchanged, Table 3.2 byte-identical, every intended insertion present, every
stale claim removed.

---

## Chapter One (applied by the author; recorded here for completeness)
All seven edits of the examiner review are in the document: the volume ×
statelessness interaction paragraphs in §1.1, the tightened gap sentence in
§1.2, the base-rate sentence in §1.2, the per-stratum budget qualifier in
§1.3.1, the honest-reporting bullet in §1.5, the two new delimitations in §1.6,
and three reference corrections (Delvin & Rojali pages 542–563 → **243–258**;
DOIs added for both Chamkar entries and Delvin; Bai et al. now cites the
peer-reviewed IEEE ISI version alongside the arXiv preprint).

## Chapter Two
| § | Change | Reason |
|---|---|---|
| 2.3 | "consistently outperform static models" → "are reported to outperform … although that advantage does not hold universally", with the counter-evidence that in the one Wazuh study reporting both, the hybrid RF+LSTM model did **not** surpass its static Random Forest baseline (96 % vs 92 % accuracy) | the thesis must not overstate the sequence-model evidence it then builds on; being accurate about contrary evidence strengthens the gap |
| 2.3 | Added: that study labels heuristically from Wazuh rule identifiers and severities and balances them with SMOTE before a random 80/20 split | connects the related work to the labelling and evaluation weaknesses (cf. §1.2, §2.5, §3.3) |
| 2.3 | Added: few studies evaluate sequence models with **session-grouped** validation | sets up the admission screen of §3.5 and the generalisation issue it addresses |
| 2.8 | Added to the synthesis: the open questions are statistical rather than architectural — how the operating point is set, whether the error budget is respected per regime, and whether the gain transfers to unseen sessions | sharpens the gap toward the study's actual contribution |

## Chapter Three
| § | Change | Reason |
|---|---|---|
| 3.2 | Reference machine specified (8-core Intel Core i5-1155G7, 23 GB RAM, KVM) and stated as the machine for all timing measurements | the thesis must name the machine the feasibility numbers come from |
| 3.2 | Windows endpoint: **1 VM**, Windows 11 Enterprise evaluation 26H2, instrumented with Security/System, PowerShell 4104 and OpenSSH; **Sysmon not deployed**, with the consequence (coarser Windows process/token granularity) stated | executed testbed; deviation-table row 6 |
| 3.2 | Attack runner hosts **the study's own instrumented ATT&CK playbooks** and the orchestration layer | executed tooling; deviation-table row 5 |
| 3.2 | Log sources corrected (no Sysmon; PowerShell 4104 and OpenSSH added) | consistency with the deployed agents |
| 3.2 | 24 GB → 23 GB RAM | measured value |
| 3.3 | Emulation rewritten: the study's own instrumented playbooks with the two stated reasons (deterministic minimal footprint; per-execution instrumenting), released with the thesis; T1110 stated as chain context and **not collected** as an execution of record | executed tooling and technique set; deviation-table row 5 |
| 3.3 | Labelling rewritten: association by **orchestrator-stamped execution window** with **per-execution** archive-marker verification (every execution, not a 10 % sample), the trade-off stated (no lineage-level precision claim) | executed labelling; deviation-table row 7 |
| 3.4.1 | Execution counts made exact: **15 executions per technique–regime cell, 165 in total**; the Windows low cell uses single-execution sessions to respect the low-regime ceiling; corpus scale stated (> 500,000 events, > 100,000 labeled malicious events), so execution count is the binding constraint | the plan is fixed at 45 sessions; the old "at least 12 … raised to 20" was a plan, not the schedule |
| 3.5 | "process ancestry depth from auditd/Sysmon traces" → "from the Linux audit trail" | Sysmon not deployed (Windows-side ancestry is coarser) |
| 3.6 | Small-stratum handling rewritten to the **implemented** rule: per-cell calibration (the last session of each technique × regime × agent cell), singleton cells contribute nothing and are reported as such, regime-level fallback if no cell qualifies, the ≥ 40-point rule with explicit flagging of shortfalls, and the per-cell census and per-stratum coverage reported so the conditional guarantees are verified rather than assumed | the previous text described hierarchical pooling with shrinkage that the code does not implement; the sufficiency claim is now conditional and checkable at the freeze |
| 3.7 | Rewritten: the target architecture is stated as the *specified* design, and the **delivered** scope is stated plainly — a frozen reference implementation consuming the same alert and raw-channel streams, plus an integration guide specifying the broker subscription, service contract and write-back payload; absence of the live deployment reported as a scope limitation | **F2-dependent — see the note below** |
| 3.8 | Primary endpoint reading corrected from "matched per-stratum false-positive budget" to "**matched aggregate 5 % false-positive budget**" (which is what Table 3.2 and pre-registration §8 already state) and the **per-stratum-matched reading added as a mandatory co-reported secondary** (baseline re-derived at the global threshold honouring the per-stratum ceiling, from calibration-split benign events only), with the note that the two readings may disagree in sign and both are reported | the body text contradicted both the thesis's own Table 3.2 and the pre-registration; pre-registration §10 entry 2 |
| 3.8 | Toolchain made exact: Python 3.12 pinned venv (scikit-learn 1.9.1, XGBoost 3.4.1, NumPy 2.5.4, SciPy 1.18.1, pandas, statsmodels) and the conformal thresholds **implemented directly** (⌈(n_s+1)(1−τ_FP)⌉-th smallest benign calibration score, strict `>`), with the freeze-hash statement | the thesis cited MAPIE/crepes, which are not used |
| 3.9 | Internal validity: custom parameter-varied playbooks, independent ground truth, **per-execution** capture verification and the session-grouped admission screen | replaces the 10 % manual-verification claim |
| 3.9 | External validity: added that if the external validation is not executed its omission is reported explicitly | closes the "stretch goal" silence (examiner finding X8) |
| 3.9 | Conclusion validity: mitigation restated as the event-level exact McNemar primary with execution-level paired tests and execution-clustered bootstrap CIs as additional lenses | consistency with the revised §3.8 |
| App. C | Topology: file server removed; the management segment hosts the analysis environment with the reference implementation | executed topology |
| App. C | Data flow rewritten to the flow as implemented (agents → manager → immutable per-day archives with hashed manifests → canonical schema + labels + capture verification → frozen scoring layer → enriched-alert payload specified for API write-back), with the live broker/microservice deployment marked as specified-but-not-operated | the appendix previously described a pipeline that was not built |

## Chapter Four
| § | Change | Reason |
|---|---|---|
| 4.1 | The plan now states the **executed** schedule (testbed and collection 20 Oct – 4 Nov 2026; code frozen before the test week began on 28 Oct; confirmatory analysis 5–12 Nov; chapters drafted 12–20 Nov), with the remaining months as slack for review, defence and submission | examiner finding X7 (the plan no longer matched reality) |
| 4.1 | Fallback paragraph rewritten around the two real decision points — the corpus rebuild and the code freeze (both before the test week) and the supervisor sign-off of the deviation log — and the row-30 early manual collection described, with the freeze-through-week-2-minus-one-session alternative retained as a documented fallback | matches the executed run sheet (`docs/a5-a6-runsheet.md`) |
| Table 4.1 | Re-baselined: month headers now read M1 (20–31 Oct 26) … M6 (Feb–Mar 27); all nine activity rows restated against the executed schedule (setup done; collection weeks 1–2 on 20–27 Oct; final week-2 session and freeze 27–28 Oct; test week 28 Oct – 4 Nov; confirmatory evaluation 1–10 Nov; writing from 12 Nov; review/defence/submission Nov–Mar) | the table previously implied a December collection and a January evaluation |

---

## Note on §3.7 — one item is contingent on the F2 decision

The delivered-scope paragraph in §3.7 is written for **F2 option A (descope)**:
a frozen reference implementation plus an integration guide, with the live
deployment explicitly reported as not operated. If the supervisor instead
chooses **F2 option B (minimal live write-back demo on one technique path)**, the
sentence *"What is delivered with this thesis is the scoring and calibration
layer as a frozen reference implementation …"* must be replaced with a
statement that the microservice is implemented and demonstrated end-to-end on
the selected technique path, and the corresponding scope limitation in §3.9
dropped. The decision itself is tracked in `docs/remaining-work.md` §F2 and
`docs/f2-options-memo.md`; the deadline for it is the A6 freeze.

---

## Alignment audit against the base paper (2026-10-20, second pass)

Every sentence in the amended document that cites **Chamkar et al. (2025)** was
checked against the paper's own text (J. Cyb. Priv. 5(2), 34, CC BY 4.0; full
text retrieved). 29 attributions were audited; the numerical and factual ones
are exact:

| Claim in the thesis | Paper's own statement | Verdict |
|---|---|---|
| RF 97.2 % accuracy, 78 % FP reduction, sub-100 ms latency | abstract + §4.2: RF accuracy 0.972; FPs 23 %→5 %; "all models … below 100 ms" | ✅ exact |
| FN rose 4 %→7 %; 73 % of misses priv-esc; 68 % low-volume; 39 % high/critical | §4.5 verbatim | ✅ exact |
| Static per-event representation (timestamp components, event type, source/destination addresses, severity) | §3.2 Table 2 feature list | ✅ exact |
| Their mitigations: ensemble voting, contextual enrichment, risk-based thresholding | §4.5 | ✅ exact (all three named) |
| No per-technique detection rates, no significance test for the FN increase, no base rates for the low-volume claim | §4.5 reports one FN breakdown only; t-tests/bootstrap are for **latency**; no attack base rates given | ✅ exact |
| Labels derived from Wazuh's own severity field (circularity) | §3.4 "Explicit Threat Level Labeling" + K-Means clustering labels | ✅ exact |
| 15,427 events, controlled laboratory, 12 endpoints, three months | §3.2 | ✅ exact |
| RF inference ≈ 45 ms; linear to 500 events/s | abstract + §4.1 | ✅ exact |
| "available on request" (data availability) | Data Availability Statement | ✅ exact |

**Three misalignments found and corrected in this pass:**
1. **The static feature list did not match the implementation.** The document
   described the static set as "event type/name, source and destination
   identifiers, severity, and the Wazuh rule identifiers and groups"; the
   implemented set (121 static keys) contains **no address or port fields** and
   does contain rule level/id/group, decoder and log source, agent, user/entity,
   Windows event id / Linux audit type, action indicators and log length. §3.5
   now states the implemented set exactly and declares the three departures from
   the published baseline list (time components omitted; rule identifiers and
   groups added; address/port fields not carried), each with its reason.
2. **An internal contradiction on Sysmon.** §1.6 still read "Windows Event
   Logs with Sysmon" while the next paragraph stated that Sysmon is not
   deployed; §1.6 now names the channels actually used. Appendix A's tooling
   column (Caldera / Atomic Red Team / Metasploit) now names the study's own
   instrumented playbooks.
3. **An unsupported quantifier and an imprecise capability list** in Chapter
   Two: "The literature **consistently** reports" → "Recent work reports", and
   the Wazuh capability list now matches the source's own list (host-based
   intrusion detection, file-integrity monitoring, vulnerability detection and
   log analysis in one freely available stack).

**Two citations added in parallel were verified as real, not hallucinated:**
- *Sah, S. (2026). Evaluation and Enhancement of Wazuh Detection Coverage Against MITRE ATT&CK Techniques in a Linux Environment.* Zenodo preprint, DOI **10.5281/zenodo.20623506** (record retrieved, Sagar Sah, 10 Jun 2026) — the thesis entry matches the record exactly.
- *Henshaw, C., & Karmakar, G. (2026). From Noise to Signal: Improving Security Log Anomaly Detection Using LLMs with Endpoint-Specific Logs.* arXiv **2608.19938** (20 Aug 2026) — real, with the quoted 68.6 % Wazuh false-negative figure on endpoint authentication anomalies.

**New deviation-table row 16 — replication fidelity of C1** — records every
departure of the replicated baseline arm from the published pipeline (the three
feature-set adaptations; no SMOTE; no random 80/20 split; fixed vocabulary in
place of importance pruning; the operating point set by the shared calibration
procedure rather than the baseline's default threshold), with the rationale that
the departures follow from the study's own design requirements and advantage
neither arm.

---

## Final pass (2026-10-20, 13:35 EAT) — tense and readability check before submission

A proposal that reads as if the study were already finished would be a
credibility problem, so the document was re-read for that specific failure mode
after the Chapter 2–4 and alignment passes.

- **§4.1 tense corrected.** The re-baselined schedule paragraph had been
  written as a post-hoc report ("the testbed **was built** and the collection
  **ran** from 20 October to 4 November 2026, the analysis code **was frozen**
  …, the confirmatory analysis **ran** …, the chapters **were drafted** …") even
  though the collection has only just begun (test week 28 Oct – 4 Nov; analysis
  5–12 Nov). It now reads as the *committed* schedule: "the testbed **is in
  place** and the collection **runs** from 20 October to 4 November 2026, the
  analysis code **will be frozen** before the test week **begins** on 28
  October, the confirmatory analysis **runs** from 5 to 12 November, and the
  chapters **are drafted** from 12 to 20 November 2026." The six-month envelope
  and the slack statement are unchanged.
- **§3.2**: the reference-machine statement now reads "the same reference
  machine" (the measurements are prospective).
- **No development-corpus numbers appear anywhere in the document** (verified by
  scan: no 49.9 %, 16.77, 134.x, 0.643 or 0.96 values), so no development
  measurement can be mistaken for a confirmatory result. The per-stratum budget
  findings are described structurally (which threshold honours the ceiling in
  every stratum) rather than as results.
- The document is therefore internally consistent with its own status: a
  **proposal** for a study whose confirmatory week has not yet been collected.
