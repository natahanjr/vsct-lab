# Chapter One — paste-ready edits

**Purpose:** exact replacement/insertion text for the seven Chapter One edits
required by the mock examiner's review (`docs/examiner-review-20261020.md` §G.3).
Written in the thesis's own register and terminology so it can be pasted into
the `.docx` and then style-normalised.

**Verification note (2026-10-20):** every factual claim in the replacement
text was checked against the primary sources — Chamkar et al. (2025) §4.5
(4 %→7 % FN, 73 % priv-esc, 68 % low-volume, 39 % high/critical impact),
Chamkar et al. (2024) (JCP 4(4), 777–793), Şahin & Mert (2026) (Electronics
15(18), 4084), Bai et al. (2025) (IEEE ISI, 151–156), Landauer et al. (2022,
2023), Angelopoulos & Bates (2023), Angelopoulos et al. (2024), Arp et al.
(2022), and Delvin & Rojali (2025) (IJAM 38(5), **243–258**).

---

## Edit (a) — §1.1, final paragraph: the volume × statelessness interaction
**Most important edit.** It closes the only logical seam in Chapter One: of the
three deficiencies in §1.2, only *uncalibrated thresholds* is volume-specific,
yet §1.1 attributes the failure to low volume.

**Replace** the paragraph that currently ends:

> "This study takes the reported false-negative regression as its point of departure. It investigates why stealthy privilege escalation evades ML-enhanced Wazuh detection, particularly when event volume is low, and develops a detection framework that preserves the false-positive gains of prior work while systematically reducing false negatives for high-impact stealthy attacks."

**With:**

> This study takes the reported false-negative regression as its point of departure. It investigates why stealthy privilege escalation evades ML-enhanced Wazuh detection, and why that evasion is most severe when event volume is low, and develops a detection framework that preserves the false-positive gains of prior work while systematically reducing false negatives for high-impact stealthy attacks.
>
> Two mechanisms operate together in that failure. First, the representation used by current pipelines is stateless: each event is classified in isolation, so the behavioural signature of a privilege-escalation chain — a foothold, reconnaissance, credential access and a privilege transition — is never observed as a sequence. Second, the decision threshold is set globally on a benign distribution dominated by high-volume traffic; when traffic thins, both the score distribution and the base rate of malicious activity shift, and the fixed threshold no longer corresponds to the intended error profile. Their interaction is what makes low-volume periods the point of failure. In a quiet window a stealthy chain emits few correlated events, so the stateless representation has even less to correlate, and the mis-set threshold is least forgiving of the residual signal that survives. The framework developed in this study addresses both mechanisms: temporal and behavioural features restore the sequence view that stateless pipelines discard, and volume-stratified conformal calibration restores regime-conditional error control that a single global threshold cannot provide.

---

## Edit (b) — §1.2, gap summary: tighten the "no method" claim
**Replace** the clause

> "…and no method validated for this setting controls the false-negative rate at an acceptable false-positive budget."

**With:**

> "…and no method has yet been validated — on host-based SIEM telemetry, for stealthy privilege escalation, and with thresholds calibrated per event-volume stratum — that controls the false-negative rate at an acceptable false-positive budget."

*Why:* the same paragraph names conformal risk control, so an unqualified "no
method" is looser than the surrounding precision and is trivially
counter-argumentable. The replacement keeps the claim's strength and makes it
survivable.

---

## Edit (c) — §1.2, theoretical framework (ii): make the base-rate argument explicit
**Insert** immediately after the existing sentence

> "(ii) Cost-sensitive learning and the base-rate fallacy explain why accuracy is misleading under extreme class imbalance and why asymmetric error costs — missing a privilege escalation vs. raising a false alarm — must drive evaluation and threshold selection (Arp et al., 2022)."

**the following sentence:**

> The base-rate argument additionally explains why the error profile of a detection pipeline is regime-dependent rather than fixed: the proportion of malicious activity in a quiet period differs from that of the pooled stream, so a threshold calibrated on the pooled distribution is mis-set in two respects at once — the score distribution shifts, and so does the prior against which the scores are read. A single global operating point therefore cannot deliver the intended error profile in every regime simultaneously, which is the formal motivation for the volume-stratified thresholds developed in Section 3.6.

*Why:* this is the theoretical bridge from "volume" to "per-stratum
calibration", and it is currently implicit. It also pre-empts the examiner
question "why is volume the right axis?".

---

## Edit (d) — §1.3.1, general objective: add the per-stratum qualifier
**Replace**

> "To design, implement, and evaluate a volume-adaptive machine learning framework that reduces false negatives for stealthy privilege escalation attacks in Wazuh-based SOC detection pipelines without degrading their false-positive performance."

**With:**

> "To design, implement, and evaluate a volume-adaptive machine learning framework that reduces false negatives for stealthy privilege escalation attacks in Wazuh-based SOC detection pipelines without degrading their false-positive performance, the false-positive budget being matched and enforced within each event-volume stratum rather than only in aggregate."

*Why:* the primary endpoint is the **low-volume** FNR, while the budget is
enforced in aggregate; the replicated baseline can satisfy the aggregate budget
while operating at an operationally infeasible allocation inside the low-volume
stratum. Naming the per-stratum budget in the objective states the intended
comparison up front.

---

## Edit (e) — §1.5, expected outcome: pre-commit to honest reporting
**Add** as a final bullet of Section 1.5:

> A confirmatory evaluation whose outcome is reported as measured: if the pre-registered primary target of a ≥ 50 % relative reduction in low-volume privilege-escalation false negatives is not attained, the study reports the measured effect with its confidence interval — including a null or partial result — together with the per-stratum false-positive allocation of the replicated baseline, which constitutes a first-order finding for SOC deployment in its own right.

*Why:* pre-specifying a target you might not reach is legitimate and
pre-registering it protects the candidate; what is not defensible is leaving the
"expected outcome" section asserting a target with no plan for the null case.

---

## Edit (f) — §1.6, delimitation: declare two more boundaries
**Insert** as a new paragraph in Section 1.6, after the sentence beginning
"The study focuses on host-based log telemetry":

> Two further boundaries are declared here rather than left to the limitations discussion. First, the Windows endpoint supports the low- and moderate-volume strata only: its ingest ceiling does not admit a high-volume regime, so any claim that depends on Windows behaviour under high-volume conditions lies outside the evidence this study provides. Second, Windows telemetry is drawn from the Security and System channels, Windows PowerShell operational logging (event 4104) and OpenSSH; Sysmon is not deployed in the study environment, and accordingly no claim of Sysmon-level process or token granularity is made for Windows events, and the granularity available for Windows is coarser than for the Linux endpoints, whose audit trail provides process ancestry directly.

*Why:* candidates who declare their own boundaries early are rewarded; the same
facts surfaced in Chapter 4's limitations read as concealment. This edit also
keeps Section 1.6 consistent with the executed study (examiner finding X2).

---

## Edit (g) — reference list: three corrections (all verified)
| Entry | Correction |
|---|---|
| Chamkar, S. A., Maleh, Y., & Gherabi, N. (2024). Security operations centers… *Journal of Cybersecurity and Privacy*, 4(4), 777–793. | **Verified correct**; add `https://doi.org/10.3390/jcp4040036` for consistency with the other entries. |
| Chamkar, S. A., Zaydi, M., Maleh, Y., & Gherabi, N. (2025). Improving threat detection in Wazuh using machine learning techniques. *Journal of Cybersecurity and Privacy*, 5(2), Article 34. | **Verified correct**; add `https://doi.org/10.3390/jcp5020034`. |
| Delvin, M. C., & Rojali. (2025). Enhancing Wazuh-based intrusion detection with machine learning, deep learning, and large language models. *International Journal of Applied Mathematics*, 38(5), 542–563. | **Page range is wrong.** The article runs **243–258** (542 is the article ID, not a page). Add `https://doi.org/10.12732/ijam.v38i5.542`. Author list confirmed correct from the PDF (Muhammad Claudio Delvin, Rojali, Binus University, Jakarta). |
| Bai, S., Zheng, X., & Zeng, D. D. (2025). CRC-SGAD… arXiv preprint arXiv:2504.02248. | A **peer-reviewed version exists**: *2025 IEEE International Conference on Intelligence and Security Informatics (ISI)*, pp. 151–156, `https://doi.org/10.1109/ISI65680.2025.11201206`. Prefer the published version (or cite both), and verify the arXiv identifier before submission. |

**Bonus finding for Section 2.3 (recommended, optional).** Delvin & Rojali
(2025) is a *second* peer-reviewed Wazuh-ML study and belongs in the literature
review, because it sharpens two of your arguments:
- it labels events heuristically from rule ID and severity (the same
  rule-derived labelling the thesis criticises in §1.2);
- its own sequence model underperforms its static one (LSTM 67 % accuracy vs
  Random Forest 96 %; RF+LSTM 92 %), using SMOTE and a random 80/20 split —
  evidence that adding sequence modelling alone does not deliver the missing
  false-negative control, which is exactly the gap your per-stratum calibration
  addresses.
One short paragraph in Section 2.3 plus one sentence in Section 2.8 would make
the related-work coverage noticeably stronger.

---

## Order of work

1. (a), (b), (c), (d) — Chapter One text, ~30 minutes, no decisions required.
2. (f) — delimitation, 10 minutes, no decisions required.
3. (e) — expected outcome, 5 minutes, but **coordinate with the supervisor**:
   it is a commitment about how a null result is presented.
4. (g) — reference list, 15 minutes.
5. §1.3.2 objective 2 wording — **depends on the F2 decision**; hold until
   F2 is settled (target 2026-10-28 12:00 EAT).
