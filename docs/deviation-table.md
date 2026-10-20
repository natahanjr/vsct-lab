# Deviation table — thesis ↔ executed study

Defense-ready companion to `docs/thesis-alignment.md` §4 (seed) and the
pre-registration's append-only §10 log. Purpose: every point where the
executed study differs from (a) the approved thesis document (2026-10-18) or
(b) pre-registration v1.0, stated **once, in one place**, with its impact on
the primary endpoint made explicit — so the defense panel finds no
undocumented divergence and the reader can check each row.

Reading rules for this table:

- **Primary endpoint** = pooled low-volume ML-layer FNR at the matched
  5 % false-positive budget, C4 (VSCT) vs C1 (global threshold), one-sided
  exact McNemar on event-level paired outcomes (pre-reg §8), with the
  execution-level paired test + cluster-robust bootstrap CIs as a
  **secondary** robustness analysis (see row 1).
- **Impact** column values: `none` (procedure/endpoint unchanged),
  `secondary` (adds or refines a secondary endpoint; primary untouched),
  `scope` (narrows a claim's scope; no endpoint change),
  `limitation` (an obligation is not delivered; stated as limitation).
- A row marked `pending` awaits a decision or a measurement and **must** be
  re-checked before the D1/D2 drafts are frozen; rows marked `declared` are
  already covered by a pre-registration §10 entry.

| # | Deviation | Thesis / pre-reg reference | What was done instead | Rationale | Impact | Status |
|---|---|---|---|---|---|---|
| 1 | **Primary test level** | Thesis §3.8 + Table 3.2: the primary endpoint is "tested at the execution level with a one-sided paired test and a cluster-robust bootstrap for confidence intervals; event-level results are descriptive". Pre-reg v1.0 §8 froze the **event-level** exact McNemar (supervisor-approved as-is). | Primary stays the **event-level** exact McNemar (pre-reg). Execution-level paired test + cluster-robust bootstrap CIs are computed **additionally** as a secondary robustness analysis (draft: `docs/f1-secondaries-plan.md`, with proposed pre-reg Appendix B definitions). | Pre-reg v1.0 is the frozen contract; the thesis prose is a higher-level description of the same comparison. Adding the execution-level view as *secondary* satisfies the thesis wording without touching the approved primary. | `secondary` | **pending** — F1 sign-off due 2026-10-28 12:00 EAT (before the A6 freeze) |
| 2 | **End-to-end FNR (rule-stage misses) + alert-volume reduction vs rule-based Wazuh** | Thesis §3.8 + Table 3.2; pre-reg §8 secondaries list (not yet computed). | Not yet computed. Feasible: the dataset already carries `rule_level` / `rule_id` / `exec_ids`, so both are derivable once the one-line rule-alert definition is fixed (F1 draft). | Required to substantiate the thesis's rule-vs-ML comparison; the data is already in the corpus. | `secondary` | **pending** — define with F1, compute after the freeze (test-week scoring) |
| 3 | **Live Wazuh integration (SO2)** | Thesis §3.7: alert ingestion → scoring → calibrated decision → enriched alert (broker + Python microservice + API write-back with ATT&CK annotations). | Not built (`pipeline/` empty). Decision required: minimal write-back demo vs **descope** to an offline reference implementation + integration guide. | Implementation cost vs defensibility: the *method* is fully specified and reproduced offline; the live path is an engineering artifact, not a statistical claim. | `limitation` (if descoped) | **pending** — supervisor decision (F2) |
| 4 | **Operational feasibility + deployment guide (SO4)** | Pre-reg §8 acceptance: end-to-end latency p95 < 100 ms, sustained ≥ 500 eps, CPU/memory overhead on the reference machine; thesis Table 3.2; EDU deployment & integration guide. | Not yet measured. Measurement must run **post-freeze** (it cannot alter the frozen analysis). Detection path and write-back path are measured separately per §8. | Cannot be measured before the freeze without invalidating the frozen pipeline; scheduled after the test week. | `limitation` if not delivered | **pending** — depends on F2 (F3) |
| 5 | **Attack emulation tooling** | Thesis §3.2 (attack-runner description) / §3.9 (internal-validity mitigation): implies Caldera / Atomic Red Team. | **Custom ATT&CK playbooks** (`attacks/`), documented, instrumented, with a stealth profile (single-command privilege escalation + immediate chain) — no Caldera / ART. | Custom playbooks are required for the *stealth profile* the study measures (single command, minimal footprint) and for deterministic per-execution instrumenting (exec ids, marker verification). Trade-off: no third-party tool baseline for the emulation layer. | `scope` — internal-validity mitigation is in §3.9; document that the emulation layer is bespoke | `declared` — document in D1 §3.2 + D2 limitations |
| 6 | **Windows telemetry without Sysmon** | Thesis §1.6, §3.2, Appendix C assume Sysmon process/token events. | Windows channels = Security/System + PowerShell 4104 + OpenSSH (`vms/win-setup.ps1` treats Sysmon as *optional*). | Sysmon was not deployable in the Windows lab (guest/agent constraints); the substituted channels still carry the events the technique relies on (verified markers 8/1/3 per execution). | `scope` — Windows telemetry granularity is coarser than Appendix C implies | `declared` — D1 §3.2 + D2 limitations |
| 7 | **Labeling method** | Thesis §3.3: process-lineage-first association + 10 % manual sample. | **Orchestrator-stamped execution windows + archive marker verification** per execution (`capture_verified`, end-to-end verified: 65 verified execs). | Stronger capture verification than the thesis method (every execution, not a 10 % sample) and no manual-annotation bottleneck; the trade-off is the absence of a lineage-level precision claim. | `scope` — no lineage-precision claim; primary endpoint unchanged (same labelled events) | `declared` — D1 §3.3 + D2 |
| 8 | **Benign scope wording** | Thesis §3.8 / pre-registration: "stratified benign samples". | Corpus = attack windows + **in-session** benign events only; idle-period benign excluded (decided 2026-10-18, pre-freeze, no outcome data used, no §10 entry needed — primary endpoint unaffected). | Faithful to pre-reg §3 (corpus) and §7 (test stream = sessions); the excluded idle-benign scope affects only the deployment-scope FP estimate. | `scope` — deployment-scope FP estimate = future work | `declared` — align D1/D2 corpus wording |
| 9 | **Windows stratum coverage** | Thesis: low- and high-volume regimes (three strata). | Windows has **low + medium only** (T1548.002; K=1 for low because a second in-session execution would exceed the < 2 eps gate; Windows medium measured 16.77 eps). No Windows **high** stratum — the ingest ceiling on the Windows endpoint. | Measured constraint of the endpoint, not a design choice; the high-regime claim rests on the three Linux techniques. | `scope` — high-regime claims are Linux-only | `declared` — D1 §3.2 + D2 |
| 10 | **External validation (AIT logs)** | Thesis §3.4 / §3.9 explicitly allow omission. | Omitted (reported as limitation + future work). | No AIT/second-lab data source inside the project's time and access budget. | `limitation` | `declared` — D2 |
| 11 | **Positioning claim (literature horizon)** | Thesis §2.8 gap sentence ("as of October 2026"). | Gap sentence kept verbatim in the intro/abstract; literature-horizon wording re-checked at writing time. | Avoids an unsupported novelty claim; the claim is time-stamped, not absolute. | `none` | `declared` — re-check before D1 final |
| 12 | **Credential scrubbing before any public release** | Repo policy E4 (private remote `natahanjr/vsct-lab` until publication). | Inline lab passwords remain in `playbooks/`, `vms/`, `measure.py`, and PLAN.md log lines; scrub is a pre-publication task. | Deliberately deferred: scrubbing would rewrite collection-side files mid-experiment and break the `plan.sha256` hash lock covering the driver + week plan. | `none` (internal), **`scope` if released publicly** | **pending** — do after the test week, before any public flip (F5) |

## Cross-check rules before the D1/D2 freeze

1. Every `pending` row must be either closed or moved into a D2 limitations
   paragraph with an explicit sentence. No row may remain silently pending.
2. Every `declared` row must appear in the matching D1 section **and** the
   D2 limitations inventory (`docs/limitations-inventory.md`) — cross-check by
   row number, not by prose.
3. Rows 1–2 (the pre-reg ↔ thesis statistical-level reconciliation) must be
   reflected in a pre-registration §10 append **before** the A6 code freeze,
   or the deviation table must state that the event-level primary stands
   unchanged and the execution-level view is post-hoc exploratory.
4. The deviation table is itself a defense artifact: no row may be edited
   after the A6 freeze without a dated note in the same table (append-only
   discipline mirrors pre-reg §10).

## Provenance

- Seed rows: `docs/thesis-alignment.md` §4 (2026-10-19, analysis session).
- Pre-registration deviations log: `docs/pre-registration.md` §10 (append-only,
  hash-chained via `docs/pre-registration.sha256`).
- F1 secondaries plan: `docs/f1-secondaries-plan.md` (2026-10-20).
- F2/F3 scope decisions: `docs/remaining-work.md` §F.
- Limitations inventory: `docs/limitations-inventory.md`.
