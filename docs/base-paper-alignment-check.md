# Base-paper alignment check — 2026-10-20

Every statement the thesis makes about the base paper (**Chamkar, Zaydi,
Maleh & Gherabi, 2025**, *Journal of Cybersecurity and Privacy* 5(2), 34,
doi:10.3390/jcp5020034) was checked against the primary source
(`/home/haaraphel/papers/Chamkar_2025_…pdf`, full text read line by line).
This file is the record; the thesis's Chapter One was amended in the same
session as a result.

## 1. Numeric claims — all exact

| Thesis states | Base paper states | |
|---|---|---|
| 97.2 % accuracy | "RF achieves 97.2% accuracy" (§4.5) | ✅ |
| 78 % reduction in false positives | "a substantial 78 % reduction in false positives (from 23 % to 5 %)" | ✅ |
| false-negative rate 4 % → 7 % | "rising from 4% to 7% compared to the rule-based baseline" | ✅ |
| 73 % of misses were privilege escalation | "primarily involving privilege escalation (73% of missed threats)" | ✅ |
| 68 % of misses in low-volume periods | "occurred mostly during low-volume periods (68%)" | ✅ |
| 39 % of misses high/critical impact | "39% were classified as high or critical impact" | ✅ |
| dataset of 15,427 events | "The dataset comprises 15,427 security events" | ✅ |
| 12 endpoints, controlled laboratory, three months | "12 different endpoints (8 Windows, 3 Linux, and 1 macOS) … over a three-month period in a controlled environment" | ✅ |
| sub-100 ms per-event processing | "sub-100 ms average latency per event" (conclusion) | ✅ |
| linear scaling to 500 events/second | "process up to 500 events per second" | ✅ |
| unsupervised detectors: DBSCAN, Isolation Forest, K-means | §3.7.2 / §4.5 | ✅ |
| supervised: Random Forest, SVM, KNN, Naive Bayes, Logistic Regression | §3.6 | ✅ |
| ensemble voting / contextual enrichment / risk-based thresholding as asserted mitigations | §4.5 | ✅ |
| Wazuh architecture: manager, indexer, dashboard | "Wazuh Manager, Wazuh Indexer (Elasticsearch-based), and Wazuh Dashboard (OpenSearch Dashboards)" | ✅ |

**No misquoted figure.** The claim the examiner's review recorded as verified
line-by-line still holds after the Chapter One amendments.

## 2. Attributive claims — five imprecisions, now corrected

| # | Thesis said | Paper actually says | Fix |
|---|---|---|---|
| A | Wazuh "combines … file integrity monitoring, **vulnerability detection**, and log analysis" (§1.1) | FIM, enhanced Windows event collection, network-connection monitoring, process-execution tracking. **No mention of vulnerability detection.** | §1.1 list corrected to the paper's own capability list |
| B | "Wazuh single-node deployment (**Wazuh 4.x via Docker Compose**) … (Chamkar et al., 2025)" (§3.2) | The paper states the **architecture**, not a version or packaging. | §3.2 now states the paper's architecture, and marks Wazuh 4.14.9 / Docker Compose as *this study's* implementation choice |
| C | "the dataset … is **not publicly available** for reproduction" (§1.2, §3.1) | Data Availability Statement: "The dataset is available upon request from the authors." | §1.2 and §3.1 now state the on-request offer and that it was **not obtained**; the replication policy rests on method-replication, which it always did |
| D | "a small, non-public dataset **labeled through the detection system** being evaluated" (§2.5) | No independent ground truth is described; the corpus *is* the system's own alerts. | §2.5 reworded as an inference ("consists of the detection system's own alerts, with no independent ground truth reported") |
| E | The baseline is "Random Forest over static event features **with a global threshold**" (§1.3.2, §3.1, §3.6, Table 3.1) | The paper describes **no decision threshold** for its Random Forest — it reports a plain binary classifier. Its "threshold" mentions are the 100 ms *latency* budget, the DBSCAN/K-means anomaly quantile and the Isolation Forest contamination rate. | The global threshold is now identified as **this study's** operating point, calibrated to the same 5 % false-positive ceiling as the proposed method. This is also a *stronger* integrity statement: the replicated baseline is held to equal false-positive cost, which the base paper's own operating point was not |

### Why E matters beyond wording

The thesis's whole contribution is a comparison between a *global* threshold
and a *per-stratum* threshold at a controlled false-positive budget. If the
base paper's Random Forest had been thresholded, that threshold would be the
thing to replicate. It was not — so the global-threshold baseline is a
necessary construction of this study, and saying so is what makes the
comparison honest. It also removes a claim the thesis could not support
("trained per the baseline study" implied a threshold the baseline study
never described).

## 3. Also re-verified in the same pass

- All 12 references exist and their metadata is correct: Chamkar et al.
  (2024) *J. Cyb. Priv.* 4(4), 777–793, doi:10.3390/jcp4040036; Chamkar et
  al. (2025) 5(2), Art. 34, doi:10.3390/jcp5020034; Pomsathit (2025) *IEEE
  Access* 13, **212973–212982**, doi:10.1109/access.2025.3639270; Delvin &
  Rojali (2025) *Int. J. Appl. Math.* 38(5), **243–258**,
  doi:10.12732/ijam.v38i5.542; Bai et al. (2025) IEEE ISI,
  doi:10.1109/isi65680.2025.11201206; Şahin & Mert (2026) *Electronics*
  15(18), 4084; Henshaw & Karmakar (2026) arXiv:2608.19938 — whose reported
  Wazuh false-negative rate of **68.6 %** on endpoint authentication
  anomalies is quoted exactly in §2.2; Sah (2026) Zenodo
  doi:10.5281/zenodo.20623506, whose "72.7 % → 100 %" coverage claim and
  discovery-technique gaps are quoted accurately in §2.2; Landauer et al.
  (2022) *IEEE TDSC* 20(4), 3466–3482 and (2023) *MLWA* 12, 100470;
  Angelopoulos & Bates (2023) *F&TML* 16(4), 494–591; Angelopoulos et al.
  (2024) *ICLR*; Arp et al. (2022) *USENIX Security* 31, 3971–3988.
- The thesis's characterisation of the base paper's *gaps* — a rule-derived
  corpus with no independent ground truth, no per-technique detection rates,
  no significance testing for the reported false-negative increase, and no
  base rates for the low-volume claim — is supported: the paper reports
  none of these, and its only 73 %/68 %/39 % figures are aggregate.

## 4. Where the corrected thesis stands

The numbers were never wrong. The *attributions* were, in five places, one
step ahead of what the paper says — the kind of drift an examiner checking
citations would find. All five are corrected in the live document; the
pristine pre-edit copies are kept as `.bak-before-ch1-edits-20261020` and
`.bak-pre-edit3-*`.

**No test-week data was involved in this check.**

---

*Sources: `/home/haaraphel/papers/Chamkar_2025_Improving_Threat_Detection_in_Wazuh_JCP_5(2)_34.pdf` (primary); Crossref, arXiv and Zenodo APIs for the reference metadata. Check performed 2026-10-20.*
