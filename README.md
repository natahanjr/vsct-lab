# VSCT Lab

A controlled Wazuh testbed and analysis pipeline for evaluating **Volume-Stratified
Conformal Thresholding (VSCT)**, a method for reducing missed privilege-escalation
activity in low-volume periods without spending more of the false-positive budget.

This repository is the experimental artefact of an MSc thesis at the Ethiopian
Defense University, College of Engineering. It contains the testbed provisioning,
the attack and benign-load orchestration, the collected telemetry, the frozen
pre-registration, and the analysis code used for the confirmatory evaluation.

> **Status.** Data collection is in the final test week, with the last
> scheduled session pending. The confirmatory analysis has not yet been run,
> and no test-week result is reported in this repository. Pre-registration
> v1.0 was approved and frozen before the test week began; the analytic plan,
> thresholds and decision rule are fixed in `docs/pre-registration.md`.
> Nightly collection is logged in `collection/CHANGELOG.md`; schedule and
> milestones are in `PLAN.md`.
>
> Once the final session lands, the frozen C1/C2 models and code are re-run on
> the test stream once, then `collection/score-final.sh` produces the primary
> result (C2 vs C1, rule-surfaced ML-layer, matched aggregate 5 % budget).

---

## 1. Background: the base paper

The study builds directly on:

> Chamkar, S. A., Zaydi, M., Maleh, Y., & Gherabi, N. (2025). *Improving
> Threat Detection in Wazuh Using Machine Learning Techniques*.
> **Journal of Cybersecurity and Privacy**, 5(2), Article 34.
> https://doi.org/10.3390/jcp5020034

That work evaluates a hybrid detection architecture in which Wazuh supplies the
telemetry and rule layer (manager, indexer and dashboard; file integrity
monitoring, Windows event collection, network-connection monitoring and process
execution tracking), and machine learning sits above the rules to catch activity
the rule engine does not surface. Its reported results are the starting point for
this thesis:

| Result reported in the base paper | Value |
|---|---|
| Random Forest accuracy | 97.2 % |
| False-positive rate, rules to hybrid | 23 % to 5 % (a 78 % reduction) |
| False-negative rate, rules to hybrid | 4 % to 7 % |
| Missed threats involving privilege escalation | 73 % |
| Missed threats occurring in low-volume periods | 68 % |
| Missed threats rated high or critical impact | 39 % |
| Corpus | 15,427 security events |
| Testbed | 12 endpoints (8 Windows, 3 Linux, 1 macOS), three months |
| Per-event inference latency | under 100 ms, linear scaling to 500 events/s |

Every figure above was checked against the primary source and is recorded, with
the exact quoted sentences, in `docs/base-paper-alignment-check.md`.

## 2. Objectives

### 2.1 General objective

To design, implement and evaluate a volume-adaptive threshold calibration method
for ML-enhanced Wazuh detection that reduces false negatives for stealthy
privilege escalation without degrading false-positive performance, with the
false-positive budget matched and enforced inside each volume stratum rather than
only in aggregate.

### 2.2 Specific objectives

- **SO1. Replicate and characterise.** Re-implement the baseline (Random Forest
  over static features with a single global threshold) on a Linux testbed,
  quantify its privilege-escalation false-negative rate in the low (under 2
  events/s) and high (50 to 150 events/s) volume regimes with at least 15
  executions per technique-regime cell, and target at least 60,000 labelled
  events.
- **SO2. Design and implement.** Develop Volume-Stratified Conformal Thresholding
  as an offline Python component that applies per-stratum thresholds to the
  baseline Random Forest scores computed from Wazuh alert exports. Live
  integration into the Wazuh pipeline is out of scope.
- **SO3. Evaluate.** Compare C1 and C2 on an identical held-out stream at a
  matched 5 % false-positive budget, using a one-sided exact McNemar test,
  bootstrap confidence intervals, execution-level secondaries and a descriptive
  measurement of scoring latency.

### 2.3 Research questions and hypotheses

- **RQ1.** To what extent does the replicated ML-enhanced Wazuh baseline miss
  stealthy privilege-escalation attacks, and how does the missed-detection rate
  differ between low-volume and high-volume regimes?
- **RQ2.** To what extent does volume-stratified conformal threshold calibration
  reduce the false-negative rate for privilege escalation at a matched
  false-positive budget, compared with a single global threshold on the same
  Random Forest detector?

- **H1.** Volume-stratified conformal thresholds significantly reduce the
  low-volume false-negative rate for privilege escalation at a matched
  false-positive budget, compared with a single global threshold (alpha = 0.05).
- **H2.** Volume-stratified conformal thresholds achieve per-stratum empirical
  false-positive rates whose absolute deviation from the 5 % target is smaller,
  and less regime-dependent, than those of a global threshold, particularly in
  low-volume periods.

## 3. Research gap

The base paper's own error analysis is the motivation for this work. Its hybrid
detector cuts false positives sharply, but false negatives rise from 4 % to 7 %,
and the misses are not spread evenly. Most of them occur during **low-volume
periods** and involve **privilege escalation**. In other words, the detector is
weakest exactly where stealthy post-compromise activity is easiest to hide: a
quiet endpoint, a small number of events, and a technique that reuses legitimate
administrative tooling.

A single global decision threshold explains part of this pattern, though not in
the simplest way. One threshold controls only the aggregate rate, so it constrains
the strata according to where the scores happen to fall rather than by design. On
the week-one development corpus, a global threshold held the aggregate benign
false-positive rate at 5 % while reaching about 50 % in the low-volume stratum and
about 1 % in the moderate stratum, and it still missed low-volume attacks. The
aggregate figure was satisfied, the low-volume stratum was badly out of control,
and no part of the design held any named stratum at the ceiling. The base paper
does not specify a decision threshold for its Random Forest, so this operating
point is a construction of the present study and is documented as such rather
than attributed to prior work.

The question this thesis asks is therefore narrow and testable:

> At the same aggregate false-positive budget, does allocating the budget **per
> volume stratum** reduce the false-negative rate for privilege-escalation
> activity in the low-volume regime, compared with a single global threshold
> over the same features and the same learner?

Stated as a gap: no existing Wazuh-based detection framework combines
statistically rigorous evaluation, per-stratum calibration, and a validated
reduction of false negatives for stealthy privilege escalation across volume
regimes. The base paper improves the false-positive side of the problem; it does
not address the volume-dependent false-negative side that its own error analysis
exposes.

## 4. Contributions

The thesis contributes the following. Results are reported as measured, and a
null or partial result is an acceptable outcome.

1. **Replication and characterisation.** A rigorous statistical description of
   the baseline's privilege-escalation false-negative failure mode, by volume
   regime, on an independent ATT&CK-mapped corpus with orchestrator-generated
   ground truth.
2. **A named method.** Volume-Stratified Conformal Thresholding, a per-stratum
   conformal calibration method for open-source SIEM detection, with a reference
   implementation that operates on Wazuh alert exports.
3. **False-positive budget concentration.** A formal characterisation and
   empirical measurement showing that an aggregate false-positive budget does not
   bound per-stratum error, and that a global threshold can satisfy the aggregate
   target while concentrating false positives in one stratum. The concentration
   ratio, the maximum per-stratum false-positive rate divided by the target, is
   reported for every condition.
4. **Evaluation practices.** A pre-registered, one-shot evaluation with matched
   error budgets, per-technique analysis, exact significance testing and a
   prospective power analysis, addressing documented weaknesses in
   machine-learning-for-security research.
5. **A reproducible artefact.** Testbed automation, labelled evaluation data and
   analysis code that can be re-run on commodity hardware, together with the
   frozen protocol and its hash chain.

The target is at least a 50 % relative reduction in low-volume privilege-
escalation false negatives at an equal false-positive budget. The observed effect
is reported with its confidence interval, and the boundary where the Random Forest
scores do not separate the classes is reported rather than assumed away.

## 5. Current progress

- **Test week:** collection is in its final session; the last scheduled Linux test
  session has not yet run. All VMs are up and the laboratory environment is stable.
- **Confirmatory analysis:** not yet run. The frozen C1/C2 code and vocabulary are
  pinned by `docs/analysis-code.sha256`; once the final session's raw pull exists,
  the pipeline is rebuilt (`parser.py` → `dataset.py` → `features.py`), the freeze
  manifest is verified, and `collection/score-final.sh` scores the test stream once.
- **Result:** no test-week result is reported anywhere in this repository. When the
  score lands, it will be reported as measured — success (≥ 50 % relative FNR
  reduction), partial (25–50 %), or not supported (< 25 %) — with the one-sided
  exact McNemar p-value and bootstrap confidence interval.

## 6. Method

### 6.1 Volume-Stratified Conformal Thresholding

Events are assigned to a volume regime from measured telemetry, using a trailing
five-minute event rate per endpoint:

| Stratum | Rate |
|---|---|
| low | under 2 events/s |
| moderate | 2 to 50 events/s |
| high | 50 events/s and above |

VSCT applies split conformal prediction separately inside each stratum. For
stratum `s`, the threshold is the `ceil((n_s + 1)(1 - tau_FP))`-th smallest
benign calibration score in that stratum, with `tau_FP = 0.05`. This yields a
distribution-free per-stratum guarantee: the benign false-positive rate stays at
or below 5 % in every stratum, not merely on average. The guarantee holds under
exchangeability of calibration and test events within a stratum, an assumption
that is stated and examined in the thesis limitations.

### 6.2 Experimental conditions

| Condition | Features | Threshold | Role |
|---|---|---|---|
| C1 | Static snapshot features | Global threshold | Replicated baseline (Random Forest, after the base paper) |
| C2 | Static + temporal/behavioural features | Volume-stratified conformal | Primary contrast: calibration plus feature effect (see section 6.3 caveat) |
| C3 | Temporal/behavioural features | Global threshold | Temporal-feature effect, exploratory |
| C4 | Temporal/behavioural features | Volume-stratified conformal | Full framework, exploratory |
| C5 | Static snapshot features | Global threshold (XGBoost) | Learner control, exploratory |

An Isolation Forest comparator is implemented as in the base paper. Deep sequence
models are out of scope.

### 6.3 Confirmatory scope

The confirmatory analysis is deliberately smaller than the full design:

- **Population:** Linux endpoints only. Windows sessions are exploratory.
- **Conditions:** C1 versus C2, both Random Forest over static features for the
  confirmatory primary contrast. In the full thesis design C2 integrates
  temporal/behavioural features; for the confirmatory test run C2 with static
  features only so the comparison isolates thresholding, not feature changes.
- **Endpoint:** the false-negative rate of the ML layer on malicious events that
  Wazuh rules already surfaced, in the low-volume stratum.
- **Budget:** aggregate 5 % benign false-positive rate for the primary reading,
  with a per-stratum-matched reading as a mandatory co-reported secondary.
- **Decision rule:** a reduction of 50 % or more is success, 25 to 50 % is
  partial, below 25 % is not supported; one-sided exact McNemar test at
  alpha = 0.05, with a 95 % session-cluster bootstrap confidence interval.

> **Caveat on C2.** The updated thesis design integrates temporal/behavioural
> features into C2 (static + temporal). If the confirmatory C2 vs C1 contrast
> uses temporal features in C2 but static features in C1, a positive result
> cannot be attributed to thresholding alone — it mixes feature and threshold
> effects. To answer RQ2 cleanly, run the primary contrast with static features
> in both arms, and report temporal-feature results (C3/C4) as exploratory.

C3 to C5, the Isolation Forest comparator, temporal features, Windows results and
the live-integration demo are retained in the repository but reported as
exploratory or optional, consistent with the final proposal of 26 October 2026.
The reasoning and the exact mapping from the proposal to the code are recorded in
`docs/final-proposal-comparison-20261030.md` and in Section 10 of the
pre-registration.

## 7. Testbed

```
                    +---------------------------+
                    |  Wazuh single node        |
                    |  manager | indexer | dash |
                    +-------------+-------------+
                                  |
             +--------------------+--------------------+
             |                    |                    |
      ubuntu-ep-1           ubuntu-ep-2           win-ep-1
      (22.04)               (22.04)               (Windows 11)
             |                    |                    |
             +----------+---------+--------------------+
                        |
                 attack-runner VM
        (playbooks, benign load generators, labels)
```

- Wazuh 4.14.9, single node, deployed with Docker Compose; the lab's configuration
  override is kept in `compose/lab-overrides/`.
- Two Ubuntu 22.04 endpoints and one Windows 11 Enterprise evaluation endpoint,
  all KVM/libvirt guests on one workstation.
- A separate attack-runner VM executes password-authenticated playbooks and
  benign load generators. It also writes the ground-truth labels, so labels never
  come from Wazuh's own rules.
- Sessions run for 900 seconds. Each session records its own measured event rate
  and a self-QC result; sessions that fail the stratum check are excluded and
  repeated.
- Telemetry is pulled from the Wazuh archives API once per day into
  `data/raw/<date>/` and published with a per-day manifest.

Attack coverage is mapped to MITRE ATT&CK: `T1078` valid accounts, `T1548.003`
sudo abuse, `T1068` exploitation for privilege escalation, and `T1548.002` UAC
bypass on Windows. Benign load is generated at calibrated rates so that the same
volume regimes are produced without attacks.

## 8. Repository layout

| Path | Contents |
|---|---|
| `00-install-prereqs.sh` to `06-create-windows-vm.sh` | Host provisioning, Wazuh deployment, VM creation, agent enrolment, archives stream, workload, Windows endpoint |
| `collect.py`, `collect-day.py`, `pull-archives.py` | Session orchestration and daily archive pulls |
| `attacks/` | Attack playbooks and execution logs |
| `benign/` | Load generators, calibration series and measured-rate mapping |
| `labels/` | Orchestrator ground truth: executions, collections, exclusions, day log |
| `collection/` | Scheduling, guardrails, day verification, preflight checks, one-shot scoring entry point |
| `analysis/` | `parser.py` to `dataset.py` to `features.py`, then `baseline.py` and `evaluate.py` |
| `pipeline/` | Replay and live-scoring demonstration path (exploratory) |
| `docs/` | Pre-registration and hash chain, run recipe, schemas, alignment checks, limitations inventory |
| `data/raw/` | Daily archive pulls with per-day content manifests (frozen corpus) |
| `compose/` | Wazuh deployment overrides |
| `vms/`, `images/`, `isos/` | VM definitions, helper scripts and local media |

Not tracked in git: VM disk images (`images/*.img`), installation media
(`isos/*.iso`), the vendored upstream `compose/wazuh-docker/` clone, derived
analysis outputs in `analysis/out/`, and runtime locks. The raw archives under
`data/raw/` are tracked because they are part of the frozen, reproducible corpus.

## 9. Reproduction

### 9.1 Testbed

```bash
sudo bash 00-install-prereqs.sh      # one-time; log out and back in afterwards
bash 01-wazuh-single-node.sh         # pulls images, deploys Wazuh, enables archives
bash 02-create-linux-vms.sh
bash 03-enroll-agents.sh
bash 04-enable-archives.sh
bash 05-endpoint-workload.sh
bash 06-create-windows-vm.sh         # optional; Windows is exploratory
```

The first Wazuh deployment pulls roughly 3 to 4 GB of images. Each script checks
for existing components before acting, so a failed step can be re-run without
rebuilding the whole lab.

### 9.2 Collection

Sessions are scheduled by `collection/run-day.sh`, which is driven by
`collection/week-plan.tsv` and guarded by a lock and a state file. Verification
and preflight:

```bash
python3 collection/verify-day.py
python3 collection/preflight-test.py
python3 collection/verify-manifest.py
```

The test-week scoring entry point is `collection/score-final.sh`. It refuses to
run unless the preflight conditions are met, the freeze manifest verifies, and the
test stream has not already been scored.

### 9.3 Analysis

The analysis environment is Python 3.12 with `analysis/requirements.txt`:

```bash
python3 -m venv ~/.venvs/vsct-analysis
~/.venvs/vsct-analysis/bin/pip install -r analysis/requirements.txt
PY=~/.venvs/vsct-analysis/bin/python

$PY analysis/parser.py
$PY analysis/dataset.py
$PY analysis/features.py            # omit --build-vocab after the freeze

$PY analysis/calib_check.py --linux-only \
    --calib-rule ids:<nine frozen calibration session ids> \
    --test-rule ids:<nine Linux test session ids>

$PY analysis/baseline.py --linux-only --features static --threshold global \
    --learner rf --calib-rule "ids:<calibration ids>" \
    --test-rule "ids:<test ids>" --save-scores --tag linux-test

$PY analysis/baseline.py --linux-only --features static --threshold stratum \
    --learner rf --calib-rule "ids:<calibration ids>" \
    --test-rule "ids:<test ids>" --save-scores --tag linux-test

$PY analysis/evaluate.py \
    --base  analysis/out/scores-C1-linux-test.ndjson.gz \
    --treat analysis/out/scores-C2-linux-test.ndjson.gz \
    --split test --primary-population rule-surfaced --budget aggregate \
    --name C2-vs-C1-linux-test
```

The exact session identifiers, flags and secondaries are in
`docs/run-recipe.md`. The calibration and test rules are frozen; they are not
re-derived at scoring time.

## 10. Data and research integrity

- **Pre-registration before outcomes.** The protocol was frozen on 18 October
  2026, before the test week. Its SHA-256 is recorded in
  `docs/pre-registration.sha256`, together with an append-only hash chain for
  every post-freeze change.
- **Append-only deviations log.** Section 10 of the pre-registration records every
  change after the freeze, with its date, rationale, impact and the file hash
  before and after. Entry 10, dated 1 November 2026, records a non-analytic
  privacy redaction of the supervisor's name; no endpoint, threshold, population,
  decision rule, dataset, label or analysis code was changed by it.
- **Freeze manifest.** `docs/analysis-code.sha256` pins every analysis source
  file, the frozen feature vocabulary, the C1/C2 reports and score exports, and
  the per-day raw archive manifests. `collection/verify-manifest.py` checks all of
  it.
- **Ground truth from the orchestrator, not the detector.** Labels come from the
  execution windows written by the attack runner, with pre-registered padding,
  never from Wazuh alert rules. A stratified sample of at least 10 % of executions
  is re-checked manually, and the estimated labelling error is reported as a
  limitation.
- **Single use of the test stream.** The test week is scored once. Model
  training, calibration, feature tuning and threshold selection never see
  test-week data.

## 11. Scope and limitations

The confirmatory claim is intentionally narrow: Linux endpoints, a static-feature
Random Forest, C1 versus C2, low-volume privilege escalation, one aggregate
false-positive budget. The following are out of scope for the confirmatory
analysis and are reported separately or not at all:

- Windows endpoints (exploratory only)
- Temporal and behavioural features (C3, C4; exploratory)
- XGBoost (C5) and the Isolation Forest comparator, both exploratory
- Live Wazuh integration, throughput and latency benchmarking
- Deep sequence models
- Real enterprise traffic: all volume regimes are produced by controlled benign
  load generators in an isolated lab

Known limitations are catalogued in `docs/limitations-inventory.md`, including the
exchangeability assumption behind the conformal guarantee, the finite number of
sessions per stratum, the small number of low-volume rule-surfaced events, and
the endpoint anti-malware configuration required to keep attack executions from
being censored.

## 12. Citation

If you refer to this artefact, please cite the thesis and the base paper:

```bibtex
@mastersthesis{nigusu2026vsct,
  author  = {Nigusu, Zekarias},
  title   = {Reducing False Negatives in Wazuh-Based Threat Detection},
  school  = {Ethiopian Defense University, College of Engineering},
  year    = {2026},
  note    = {Experimental artefact: https://github.com/natahanjr/vsct-lab}
}

@article{chamkar2025hybrid,
  author  = {Chamkar, Samir Achraf and Zaydi, Mounia and Maleh, Yassine
             and Gherabi, Noreddine},
  title   = {Improving Threat Detection in Wazuh Using Machine Learning
             Techniques},
  journal = {Journal of Cybersecurity and Privacy},
  volume  = {5},
  number  = {2},
  pages   = {34},
  year    = {2025},
  doi     = {10.3390/jcp5020034}
}
```

## 13. Contact

Zekarias Nigusu, MSc candidate, Ethiopian Defense University.
Repository: https://github.com/natahanjr/vsct-lab (private during collection).
