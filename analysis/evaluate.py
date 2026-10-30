"""VSCT analysis — Step 5: paired evaluation (Δ, exact McNemar, bootstrap CIs).

Loads two per-event score exports produced by ``analysis/baseline.py
--save-scores`` (``scores-<cond>-<tag>.ndjson.gz``), verifies that both
exports describe the identical event stream, and computes the pre-registered
evaluation (docs/pre-registration.md §8):

  * **Primary endpoint** — relative reduction in the low-volume ML-layer
    FNR: Δ = 1 − FNR_treat(low) / FNR_base(low), read at the pre-registered
    **aggregate** 5 % budget (``--budget aggregate``, the default; each
    condition at the operating point it was calibrated to, no post-hoc
    tuning — §7). The **per-stratum-matched** reading (``--budget matched``)
    is a mandatory co-reported secondary (§10 entry 2); both readings are
    always computed and reported. Significance: one-sided exact McNemar test
    (binomial sign test on discordant pairs b = base-miss & treat-detect vs
    c = treat-miss & base-detect), plus a 95 % event-level bootstrap CI
    for Δ.
  * **Verdict** (§8 constants, not adjustable): success when Δ ≥ 50 % and
    p < 0.05; partial when 25 % ≤ Δ < 50 % and p < 0.05; otherwise not
    achieved.
  * **Secondary** — per-stratum Δ/FNR/FP with bootstrap CIs, per-technique
    Δ + p + CI, achieved FP vs the τ_FP = 5 % ceiling (coverage), the FPBC
    allocation profile per condition (shares a_s = FP_s / Σ_j FP_j and
    concentration ratio C = max_s FPR_s / τ_FP — thesis §3.8),
    precision/recall/F1 and PR-AUC per condition.

Pairing: exports list events in deterministic collection order (same days +
same split rules ⇒ same order), so streams pair positionally after a
doc_id-by-doc_id verification; if the orders differ the harness falls back
to a doc_id join and reports unmatched counts. Label/stratum/technique must
match exactly — a mismatch aborts.

Dev mode: use ``--split calib`` (or ``train``) while the corpus is
incomplete; such reports carry ``dev: true`` and are mechanics checks only.

Run (after e.g. two baseline runs with --save-scores):
    ~/.venvs/vsct-analysis/bin/python analysis/evaluate.py \
        --base analysis/out/scores-C1-dev.ndjson.gz \
        --treat analysis/out/scores-C4-dev.ndjson.gz --split calib
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import os
import re
import sys
import time

import numpy as np
from scipy.stats import binomtest
from sklearn.metrics import average_precision_score

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "analysis", "out")

TAU_FP = 0.05        # pre-registration §6 ceiling
SUCCESS_DELTA = 0.50  # pre-registration §8
PARTIAL_DELTA = 0.25
ALPHA = 0.05

STRATA = ("low", "moderate", "high")


# ----------------------------------------------------------------- helpers

def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def frac(num, den):
    return None if den == 0 else float(num) / den


def parse_name(path: str) -> str:
    m = re.match(r"scores-([^-]+)-.*\.ndjson\.gz$", os.path.basename(path))
    return m.group(1) if m else "?"


def load_scores(path: str) -> dict:
    """-> {split: {doc_id, y, stratum, tech, score, alert}} arrays."""
    days = ("train", "calib", "test")
    parts = {s: {k: [] for k in
                 ("doc_id", "y", "stratum", "tech", "score", "alert",
                  "exec_id", "rule_level")}
             for s in days}
    with gzip.open(path, "rt") as f:
        for line in f:
            r = json.loads(line)
            p = parts[r["split"]]
            for k in p:
                p[k].append(r.get(k))
    out = {}
    for s, p in parts.items():
        rl = p["rule_level"]
        # -1 marks "field absent" (score exports built before the 2026-10-20
        # change); it is never counted as a rule-stage miss.
        rl = np.asarray([(-1 if v is None else int(v)) for v in rl],
                        dtype=np.int64)
        out[s] = {
            "doc_id": np.asarray(p["doc_id"], dtype=object),
            "y": np.asarray(p["y"], dtype=np.int8),
            "stratum": np.asarray(p["stratum"], dtype=object),
            "tech": np.asarray(p["tech"], dtype=object),
            "score": np.asarray(p["score"], dtype=np.float64),
            "alert": np.asarray(p["alert"], dtype=bool),
            "exec_id": np.asarray(p["exec_id"], dtype=object),
            "rule_level": rl,
        }
    return out


def pair_split(base: dict, treat: dict, split: str) -> tuple[dict, dict]:
    """Align the two exports on the identical stream. -> (paired, note)"""
    b, t = base[split], treat[split]
    n_b, n_t = len(b["doc_id"]), len(t["doc_id"])
    if n_b == n_t and np.array_equal(b["doc_id"], t["doc_id"]):
        note = {"mode": "positional", "unmatched": 0,
                "base_only": 0, "treat_only": 0}
    else:
        bmap = {}
        for i, d in enumerate(b["doc_id"]):
            bmap.setdefault(d, i)
        idx_b, idx_t, missing = [], [], 0
        for j, d in enumerate(t["doc_id"]):
            i = bmap.get(d)
            if i is None:
                missing += 1
            else:
                idx_b.append(i)
                idx_t.append(j)
        if not idx_b:
            sys.exit(f"no shared events on split {split}")
        ib, it = np.asarray(idx_b, int), np.asarray(idx_t, int)
        note = {"mode": "join", "unmatched": int(missing),
                "base_only": int(n_b - len(ib)), "treat_only": int(missing)}
        b = {k: v[ib] for k, v in b.items()}
        t = {k: v[it] for k, v in t.items()}
    mism = {"y": int((b["y"] != t["y"]).sum()),
            "stratum": int((b["stratum"] != t["stratum"]).sum()),
            "tech": int((b["tech"] != t["tech"]).sum())}
    if mism["y"] or mism["stratum"]:
        sys.exit(f"inconsistent pairing on split {split}: {mism}")
    note["label_mismatches"] = mism
    out = {
        "n": len(b["y"]),
        "y": b["y"], "stratum": b["stratum"], "tech": b["tech"],
        "score_base": b["score"], "score_treat": t["score"],
        "alert_base": b["alert"], "alert_treat": t["alert"],
        "exec_id": b["exec_id"], "rule_level": b["rule_level"],
    }
    return out, note


# -------------------------------------------------------------- statistics

def mcnemar(fn_base: np.ndarray, fn_treat: np.ndarray):
    """One-sided exact McNemar: H1 = treat improves (b > c)."""
    b = int((fn_base & ~fn_treat).sum())   # base misses, treat detects
    c = int((~fn_base & fn_treat).sum())   # treat misses, base detects
    if b + c == 0:
        return b, c, 1.0
    p = float(binomtest(b, b + c, 0.5, alternative="greater").pvalue)
    return b, c, p


def boot_mean_ci(x: np.ndarray, rng, b_iter: int,
                 chunk: int = 5_000_000):
    """95 % percentile CI of the mean of a boolean array (event bootstrap)."""
    n = len(x)
    if n == 0:
        return None, None
    xf = x.astype(np.float64)
    out = np.empty(b_iter)
    step = max(1, min(b_iter, int(chunk // max(n, 1))))
    i = 0
    while i < b_iter:
        c = min(step, b_iter - i)
        idx = rng.integers(0, n, size=(c, n))
        out[i:i + c] = xf[idx].mean(axis=1)
        i += c
    lo, hi = np.percentile(out, [2.5, 97.5])
    return float(lo), float(hi)


def boot_delta_ci(fn_base: np.ndarray, fn_treat: np.ndarray, rng,
                  b_iter: int, chunk: int = 5_000_000):
    """95 % percentile CI for Δ (paired event bootstrap, nan if FNR=0)."""
    n = len(fn_base)
    if n == 0:
        return None, None
    f1 = fn_base.astype(np.float64)
    f4 = fn_treat.astype(np.float64)
    out = np.empty(b_iter)
    step = max(1, min(b_iter, int(chunk // max(n, 1))))
    i = 0
    while i < b_iter:
        c = min(step, b_iter - i)
        idx = rng.integers(0, n, size=(c, n))
        m1 = f1[idx].mean(axis=1)
        m4 = f4[idx].mean(axis=1)
        out[i:i + c] = np.where(m1 > 0, 1.0 - m4 / np.maximum(m1, 1e-12),
                                np.nan)
        i += c
    out = out[~np.isnan(out)]
    if len(out) == 0:
        return None, None
    lo, hi = np.percentile(out, [2.5, 97.5])
    return float(lo), float(hi)


def compare_subset(fn_base: np.ndarray, fn_treat: np.ndarray, rng,
                   b_iter: int) -> dict:
    """Δ + exact McNemar + CIs for one malicious subset."""
    n = int(len(fn_base))
    if n == 0:
        return {"n": 0, "fnr_base": None, "fnr_treat": None, "delta": None,
                "delta_ci95": [None, None], "fnr_base_ci95": [None, None],
                "fnr_treat_ci95": [None, None],
                "mcnemar_b": 0, "mcnemar_c": 0, "p_one_sided": None,
                "both_miss": 0, "both_detect": 0}
    fnr1 = float(fn_base.mean())
    fnr4 = float(fn_treat.mean())
    delta = (1.0 - fnr4 / fnr1) if fnr1 > 0 else \
        (0.0 if fnr4 == 0 else None)
    b, c, p = mcnemar(fn_base, fn_treat)
    d_lo, d_hi = boot_delta_ci(fn_base, fn_treat, rng, b_iter)
    f1_lo, f1_hi = boot_mean_ci(fn_base, rng, b_iter)
    f4_lo, f4_hi = boot_mean_ci(fn_treat, rng, b_iter)
    return {"n": n, "fnr_base": fnr1, "fnr_treat": fnr4, "delta": delta,
            "delta_ci95": [d_lo, d_hi],
            "fnr_base_ci95": [f1_lo, f1_hi],
            "fnr_treat_ci95": [f4_lo, f4_hi],
            "mcnemar_b": b, "mcnemar_c": c, "p_one_sided": p,
            "both_miss": int((fn_base & fn_treat).sum()),
            "both_detect": int((~fn_base & ~fn_treat).sum())}


def verdict(delta, p) -> str:
    if delta is None or p is None:
        return "n/a"
    if delta >= SUCCESS_DELTA and p < ALPHA:
        return "success"
    if delta >= PARTIAL_DELTA and p < ALPHA:
        return "partial"
    return "not_achieved"


# ------------------------------------------- budget-matched operating points

def conformal_threshold(scores: np.ndarray, tau: float = TAU_FP):
    """Finite-sample split-conformal threshold (pre-registration §6 step 3)."""
    n = len(scores)
    if n == 0:
        return None, 0
    k = math.ceil((n + 1) * (1 - tau))
    if k > n:
        return float("inf"), k
    return float(np.sort(scores)[k - 1]), k


def per_stratum_compliant_threshold(base: dict, tau: float = TAU_FP):
    """The single global threshold that honours the per-stratum FP ceiling.

    Pre-registration §6 gives the *stratified* (Mondrian) conformal
    thresholds t_s. A single global threshold that satisfies the same
    per-stratum ceiling in **every** stratum is max_s(t_s) — the most
    conservative of them.

    This is the like-for-like counterpart to VSCT: the global-threshold
    baseline is re-derived at an operating point where it carries exactly the
    same per-stratum false-positive guarantee as the treatment, so that the
    comparison in the primary stratum measures *detection* rather than *how
    each method spent a shared aggregate error budget*.

    Derived from the **calibration split's benign events only** (pre-reg §7:
    "threshold selection for every condition ... is performed exclusively on
    the calibration split"), so it introduces no test-stream tuning.

    Returns (threshold, per_stratum_thresholds, coverage).
    """
    cal = base["calib"]
    ben = cal["y"] == 0
    t_s, k_s = {}, {}
    for s in STRATA:
        m = ben & (cal["stratum"] == s)
        if not m.any():
            continue
        t, k = conformal_threshold(cal["score"][m], tau)
        t_s[s] = t
        k_s[s] = k
    if not t_s:
        return None, {}, {}
    t_global = max(t_s.values())
    coverage = {}
    for s, t in t_s.items():
        m = ben & (cal["stratum"] == s)
        coverage[s] = {"n_benign": int(m.sum()),
                        "fp_rate": float((cal["score"][m] > t_global).mean()),
                        "per_stratum_threshold": t}
    return t_global, t_s, {"thresholds": coverage, "n_min": None}


def cluster_bootstrap_delta(fn_base: np.ndarray, fn_treat: np.ndarray,
                             clusters: np.ndarray, rng, b_iter: int,
                             chunk: int = 5_000_000):
    """95 % CI for Δ with a **cluster (execution) bootstrap**.

    Events inside one execution are not independent (thesis §3.8), so the
    event-level bootstrap understates the uncertainty. This resamples whole
    executions with replacement and recomputes Δ on each resample.
    """
    n = len(fn_base)
    if n == 0:
        return None, None
    uniq = np.unique(clusters)
    if len(uniq) < 2:
        return None, None
    idx_by_cluster = [np.flatnonzero(clusters == c) for c in uniq]
    f1 = fn_base.astype(np.float64)
    f4 = fn_treat.astype(np.float64)
    out = np.empty(b_iter)
    i = 0
    while i < b_iter:
        c = min(len(uniq), max(1, int(chunk // max(n, 1))))
        pick = rng.integers(0, len(uniq), size=c)
        rows = np.concatenate([idx_by_cluster[p] for p in pick])
        m1 = f1[rows].mean()
        m4 = f4[rows].mean()
        out[i] = (1.0 - m4 / m1) if m1 > 0 else np.nan
        i += 1
    out = out[~np.isnan(out)]
    if len(out) == 0:
        return None, None
    lo, hi = np.percentile(out, [2.5, 97.5])
    return float(lo), float(hi)


def execution_level(fn_base: np.ndarray, fn_treat: np.ndarray,
                    exec_ids: np.ndarray, rng, b_iter: int) -> dict:
    """Execution-level secondary: an execution counts as detected when at
    least one of its malicious events is alerted (thesis §3.8)."""
    uniq = np.unique(exec_ids)
    miss_base, miss_treat, sizes = [], [], []
    for e in uniq:
        m = exec_ids == e
        if not m.any():
            continue
        # An execution is missed iff ALL of its malicious events are missed;
        # equivalently, it is detected iff >=1 malicious event is alerted.
        # The inputs contain malicious events only (the call sites mask to the
        # primary population before calling this function).
        miss_base.append(bool(fn_base[m].all()))
        miss_treat.append(bool(fn_treat[m].all()))
        sizes.append(int(m.sum()))
    if not miss_base:
        return {"n_executions": 0}
    miss_b = np.asarray(miss_base)
    miss_t = np.asarray(miss_treat)
    b = int((miss_b & ~miss_t).sum())
    c = int((~miss_b & miss_t).sum())
    p = float(binomtest(b, b + c, 0.5, alternative="greater").pvalue) \
        if (b + c) else 1.0
    fnr_b = float(miss_b.mean())
    fnr_t = float(miss_t.mean())
    delta = (1.0 - fnr_t / fnr_b) if fnr_b > 0 else (
        0.0 if fnr_t == 0 else None)
    return {"n_executions": len(miss_b),
            "exec_fnr_base": fnr_b, "exec_fnr_treat": fnr_t,
            "exec_delta": delta,
            "exec_delta_ci95": boot_delta_ci(miss_b, miss_t, rng, b_iter),
            "mcnemar_b": b, "mcnemar_c": c, "p_one_sided": p,
            "both_miss": int((miss_b & miss_t).sum()),
            "both_detect": int((~miss_b & ~miss_t).sum()),
            "note": "execution-level secondary (thesis §3.8): an execution "
                    "counts as detected if >=1 of its malicious events is "
                    "alerted"}


def end_to_end_view(fn_base: np.ndarray, fn_treat: np.ndarray,
                    rule_level: np.ndarray, y: np.ndarray) -> dict:
    """End-to-end vs ML-layer view of the false negatives (thesis §3.8).

    * **rule-stage misses** — malicious events on which Wazuh's own rules
      never fired (rule_level == 0). No ML layer can recover these; they
      bound the end-to-end false-negative rate from below.
    * **ML-layer false negatives** — malicious events the rules *did* surface
      but the ML scoring layer suppressed. This is the quantity the framework
      can change relative to the baseline.
    """
    mal = y == 1
    known = rule_level >= 0
    rule_miss = mal & known & (rule_level <= 0)
    ml_layer = mal & known & (rule_level > 0)
    unknown = int((mal & ~known).sum())
    out = {
        "n_malicious": int(mal.sum()),
        "n_rule_level_unknown": unknown,
        "n_rule_stage_misses": int(rule_miss.sum()),
        "rule_stage_miss_rate": (float(rule_miss.sum()) / int(mal.sum())
                                 if mal.sum() else None),
        "n_ml_layer": int(ml_layer.sum()),
        "ml_layer_fnr_base": (float(fn_base[ml_layer].mean())
                              if ml_layer.sum() else None),
        "ml_layer_fnr_treat": (float(fn_treat[ml_layer].mean())
                               if ml_layer.sum() else None),
    }
    out["end_to_end_fnr_base"] = (
        float((fn_base[mal].sum()) / int(mal.sum())) if mal.sum() else None)
    out["end_to_end_fnr_treat"] = (
        float((fn_treat[mal].sum()) / int(mal.sum())) if mal.sum() else None)
    return out


# -------------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True, help="score export of the base "
                    "condition (e.g. C1)")
    ap.add_argument("--treat", required=True, help="score export of the "
                    "treatment condition (e.g. C4)")
    ap.add_argument("--base-name", help="override condition name")
    ap.add_argument("--treat-name", help="override condition name")
    ap.add_argument("--split", choices=["train", "calib", "test"],
                    default="test")
    ap.add_argument("--primary-stratum", default="low",
                    choices=list(STRATA))
    ap.add_argument("--budget", choices=["aggregate", "matched"],
                    default="aggregate",
                    help="which false-positive budget the PRIMARY endpoint is "
                         "read under. 'aggregate' (default): the "
                         "pre-registered reading — each arm at the operating "
                         "point it was calibrated to, and the policy stated in "
                         "proposal §3.8. 'matched': the global-threshold "
                         "baseline is re-derived at the per-stratum-compliant "
                         "threshold, so both arms carry the same per-stratum "
                         "FP guarantee and the comparison isolates detection "
                         "rather than error-budget allocation. Both readings "
                         "are ALWAYS computed and reported; this flag only "
                         "selects which one is labelled primary.")
    ap.add_argument("--primary-population",
                    choices=["all", "rule-surfaced"],
                    default="rule-surfaced",
                    help="population for the PRIMARY endpoint and its "
                         "secondary breakdowns. 'rule-surfaced' (default; "
                         "final 26-Oct proposal §3.8): malicious events that "
                         "Wazuh rules surfaced (rule_level > 0), i.e. the "
                         "ML-layer denominator; rule-stage misses are reported "
                         "separately in the end-to-end block. 'all': all "
                         "labelled malicious events (pre-registration v1.0 "
                         "wording; retained for the mandatory end-to-end "
                         "secondary).")
    ap.add_argument("--bootstrap", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--name", help="report name (default <treat>-vs-<base>-"
                    "<split>)")
    args = ap.parse_args()

    t0 = time.time()
    base_name = args.base_name or parse_name(args.base)
    treat_name = args.treat_name or parse_name(args.treat)

    base = load_scores(args.base)
    treat = load_scores(args.treat)
    paired, note = pair_split(base, treat, args.split)
    if paired["n"] == 0:
        sys.exit(f"no events on split {args.split} — pick an available "
                 f"split (--split calib while the corpus is incomplete)")

    rng = np.random.default_rng(args.seed)
    y = paired["y"]
    stratum = paired["stratum"]
    tech = paired["tech"]
    mal = y == 1
    ben = y == 0
    alert_base, alert_treat = paired["alert_base"], paired["alert_treat"]
    fn_base = mal & ~alert_base
    fn_treat = mal & ~alert_treat

    # ---- primary population (final 26-Oct proposal §3.8) -----------------
    # The ML-layer rate counts malicious events that Wazuh rules surfaced but
    # the ML scoring layer suppressed.  Rule-stage misses (rule_level == 0)
    # cannot be recovered by any ML layer and belong to the end-to-end rate.
    rule_known = paired["rule_level"] >= 0
    rule_surfaced = mal & rule_known & (paired["rule_level"] > 0)
    if args.primary_population == "rule-surfaced":
        pop = rule_surfaced
    else:
        pop = mal
    population = {
        "name": args.primary_population,
        "n_malicious_all": int(mal.sum()),
        "n_rule_surfaced": int(rule_surfaced.sum()),
        "n_rule_stage_misses": int((mal & rule_known
                                    & (paired["rule_level"] <= 0)).sum()),
        "n_rule_level_unknown": int((mal & ~rule_known).sum()),
        "n_primary_population": int(pop.sum()),
    }

    dev = args.split != "test"
    print(f"pair: {treat_name} vs {base_name} | split: {args.split} | "
          f"paired events: {paired['n']} "
          f"(malicious {int(mal.sum())}, benign {int(ben.sum())}) | "
          f"pairing: {note['mode']}")
    print(f"primary population: {args.primary_population} "
          f"(n={population['n_primary_population']}; "
          f"all malicious={population['n_malicious_all']}; "
          f"rule-stage misses={population['n_rule_stage_misses']}; "
          f"rule-level unknown={population['n_rule_level_unknown']})")
    if note["mode"] == "join" and note["unmatched"]:
        print(f"  warning: {note['unmatched']} treat-only / "
              f"{note['base_only']} base-only events", file=sys.stderr)

    # ---- budget-matched operating point for the baseline arm -------------
    # The global-threshold baseline, re-derived at the single threshold that
    # honours the per-stratum FP ceiling in every stratum (max_s t_s). The
    # treatment arm already carries that guarantee by construction.
    t_compliant, t_strata, coverage = per_stratum_compliant_threshold(base)
    if t_compliant is None:
        sys.exit("no calibration-split benign events — cannot derive a "
                 "budget-matched operating point")
    alert_base_matched = paired["score_base"] > t_compliant
    fn_base_matched = mal & ~alert_base_matched

    # per-stratum (primary = the pre-registered primary stratum) + technique.
    # The primary population is rule-surfaced by default (final proposal
    # §3.8); the all-event/end-to-end view is reported separately below.
    by_stratum = {}
    for s in STRATA:
        m = pop & (stratum == s)
        by_stratum[s] = compare_subset(fn_base[m], fn_treat[m], rng,
                                       args.bootstrap)
    by_stratum_matched = {}
    for s in STRATA:
        m = pop & (stratum == s)
        by_stratum_matched[s] = compare_subset(fn_base_matched[m],
                                                fn_treat[m], rng, args.bootstrap)
    primary_pool = by_stratum_matched if args.budget == "matched" else by_stratum
    primary = dict(primary_pool[args.primary_stratum])
    primary["stratum"] = args.primary_stratum
    primary["budget"] = args.budget
    primary["population"] = args.primary_population
    primary["n_primary_population"] = int(pop.sum())
    primary["n_rule_stage_misses_excluded"] = (
        population["n_rule_stage_misses"]
        if args.primary_population == "rule-surfaced" else 0)
    primary["verdict"] = verdict(primary["delta"], primary["p_one_sided"])
    by_technique = {}
    for t in sorted({t for t in tech[pop] if t}):
        m = pop & (tech == t)
        by_technique[t] = compare_subset(fn_base[m], fn_treat[m], rng,
                                         args.bootstrap)

    # achieved false-positive rates vs the ceiling (coverage) + the FPBC
    # allocation profile (thesis §3.8; pre-reg §10 entry 2): shares
    # a_s = FP_s / Σ_j FP_j and concentration ratio C = max_s (FPR_s / τ_FP).
    # The baseline appears under both budget readings; the treatment carries
    # the same thresholds under both by construction.
    fp = {}
    for cond, al in ((base_name, alert_base), (treat_name, alert_treat),
                     (base_name + "@matched-budget", alert_base_matched)):
        entry = {"overall": None, "by_stratum": {}, "tau": TAU_FP}
        fp_counts = {}
        n_o = int(ben.sum())
        if n_o:
            rate = float(al[ben].mean())
            lo, hi = boot_mean_ci(al[ben], rng, args.bootstrap)
            entry["overall"] = {"n": n_o, "rate": rate, "ci95": [lo, hi],
                                "deviation_from_tau": rate - TAU_FP}
        for s in STRATA:
            m = ben & (stratum == s)
            n_s = int(m.sum())
            if n_s == 0:
                entry["by_stratum"][s] = {"n": 0, "rate": None}
                fp_counts[s] = None
                continue
            rate = float(al[m].mean())
            lo, hi = boot_mean_ci(al[m], rng, args.bootstrap)
            entry["by_stratum"][s] = {"n": n_s, "rate": rate,
                                      "ci95": [lo, hi],
                                      "deviation_from_tau": rate - TAU_FP}
            fp_counts[s] = int(al[m].sum())
        total_fp = sum(v for v in fp_counts.values() if v is not None)
        present = [(v["rate"], s) for s, v in entry["by_stratum"].items()
                   if v["rate"] is not None]
        entry["allocation"] = {
            "alpha": TAU_FP,
            "fp_counts": fp_counts,
            "shares": {s: (frac(v, total_fp) if v is not None else None)
                       for s, v in fp_counts.items()},
            "C": (max(present)[0] / TAU_FP if present else None),
            "worst_stratum": (max(present)[1] if present else None),
            "definition": "a_s = FP_s / Σ_j FP_j; C = max_s (FPR_s / τ_FP) — "
                          "thesis §3.8 FPBC allocation profile; strata with "
                          "no benign events are null",
        }
        fp[cond] = entry

    # confusion + PR-AUC per condition (event level, whole split)
    conf, prauc = {}, {}
    for cond, al, sc in ((base_name, alert_base, paired["score_base"]),
                         (treat_name, alert_treat, paired["score_treat"])):
        tp = int((mal & al).sum())
        fp_n = int((ben & al).sum())
        fn_n = int((mal & ~al).sum())
        tn = int((ben & ~al).sum())
        prec = frac(tp, tp + fp_n)
        rec = frac(tp, tp + fn_n)
        conf[cond] = {"tp": tp, "fp": fp_n, "fn": fn_n, "tn": tn,
                      "precision": prec, "recall": rec,
                      "f1": frac(2 * prec * rec, prec + rec)
                      if prec is not None and rec is not None
                      and (prec + rec) > 0 else None}
        prauc[cond] = (float(average_precision_score(y, sc))
                       if len(np.unique(y)) > 1 else None)

    # secondary effectiveness on the ML-layer population (final proposal
    # §3.8): precision/recall/F1/PR-AUC over benign + rule-surfaced malicious
    # events, i.e. the events the scoring layer can actually act on.
    conf_ml, prauc_ml = {}, {}
    ml_mask = ben | rule_surfaced
    y_ml = rule_surfaced[ml_mask].astype(np.int8)
    for cond, al, sc in ((base_name, alert_base, paired["score_base"]),
                         (treat_name, alert_treat, paired["score_treat"])):
        tp = int((rule_surfaced & al).sum())
        fp_n = int((ben & al).sum())
        fn_n = int((rule_surfaced & ~al).sum())
        tn = int((ben & ~al).sum())
        prec = frac(tp, tp + fp_n)
        rec = frac(tp, tp + fn_n)
        conf_ml[cond] = {"tp": tp, "fp": fp_n, "fn": fn_n, "tn": tn,
                         "precision": prec, "recall": rec,
                         "f1": frac(2 * prec * rec, prec + rec)
                         if prec is not None and rec is not None
                         and (prec + rec) > 0 else None}
        prauc_ml[cond] = (float(average_precision_score(y_ml, sc[ml_mask]))
                          if len(np.unique(y_ml)) > 1 else None)

    # ---- cluster-robust (execution-level) uncertainty on the primary -----
    prim_mask = pop & (stratum == args.primary_stratum)
    base_for_primary = (fn_base_matched if args.budget == "matched" else fn_base)
    has_exec = np.array([e is not None for e in paired["exec_id"][prim_mask]],
                         dtype=bool)
    if has_exec.all():
        cr_lo, cr_hi = cluster_bootstrap_delta(
            base_for_primary[prim_mask], fn_treat[prim_mask],
            paired["exec_id"][prim_mask], rng, args.bootstrap)
    else:
        cr_lo, cr_hi = None, None

    # ---- execution-level secondary (thesis §3.8) --------------------------
    valid_exec = paired["exec_id"][prim_mask]
    ok = np.array([e is not None for e in valid_exec], dtype=bool)
    if ok.any():
        exec_stats = execution_level(
            base_for_primary[prim_mask][ok], fn_treat[prim_mask][ok],
            valid_exec[ok], rng, args.bootstrap)
    else:
        exec_stats = {"n_executions": 0,
                      "note": "no execution ids on the exported stream — "
                              "re-run baseline.py with --save-scores on a "
                              "build that carries exec_id"}

    # ---- end-to-end vs ML-layer false negatives ---------------------------
    e2e = end_to_end_view(base_for_primary, fn_treat, paired["rule_level"], y)

    def _exec_view(mask: np.ndarray) -> dict:
        e = paired["exec_id"][mask]
        ok = np.array([x is not None for x in e], dtype=bool)
        if not ok.any():
            return {"n_executions": 0}
        return execution_level(base_for_primary[mask][ok], fn_treat[mask][ok],
                               e[ok], rng, args.bootstrap)

    # Thesis §3.8: both the ML-layer and end-to-end rates are measured at
    # event and execution level.  The primary execution-level lens uses the
    # selected primary population above; these two blocks keep the full
    # end-to-end and rule-surfaced views side by side.
    e2e["execution_level_end_to_end"] = _exec_view(mal)
    e2e["execution_level_ml_layer"] = _exec_view(rule_surfaced)

    # ---- alert volume vs rule-based Wazuh ---------------------------------
    # rule-based Wazuh alerts on every event that carries a rule; the ML
    # layer alerts on the events it surfaces. Volume reduction is the
    # analyst-burden proxy.
    rule_alert = paired["rule_level"] > 0
    n_rule_known = int((paired["rule_level"] >= 0).sum())
    n_events = int(len(y))
    alert_volume = {
        "rule_based_alerts": int(rule_alert.sum()),
        "rule_based_alert_rate": (float(rule_alert.mean()) if n_events else None),
        "n_events_with_rule_level": n_rule_known,
        "ml_layer_alerts_base": int(alert_base.sum()),
        "ml_layer_alerts_treat": int(alert_treat.sum()),
        "alert_reduction_base": (float(1.0 - alert_base.sum() / max(rule_alert.sum(), 1))),
        "alert_reduction_treat": (float(1.0 - alert_treat.sum() / max(rule_alert.sum(), 1))),
        "note": "rule-based Wazuh = every event carrying a Wazuh rule "
                "(rule_level > 0); analyst-burden proxy, §8 secondary",
    }

    ps = primary
    print(f"primary ({ps['stratum']}, budget={ps['budget']}): "
          f"FNR base={ps['fnr_base']:.3f} treat={ps['fnr_treat']:.3f} | "
          f"Δ={ps['delta']:.3f} "
          f"[{ps['delta_ci95'][0]:.3f}, {ps['delta_ci95'][1]:.3f}] | "
          f"McNemar b={ps['mcnemar_b']} c={ps['mcnemar_c']} "
          f"p={ps['p_one_sided']:.4f} | verdict "
          f"{'(dev) ' if dev else ''}{ps['verdict']}"
          if ps["delta"] is not None else "primary: insufficient data")
    if cr_lo is not None:
        print(f"  cluster-robust (execution) CI for Δ: "
              f"[{cr_lo:.3f}, {cr_hi:.3f}]")
    other = "aggregate" if args.budget == "matched" else "matched"
    op = by_stratum if other == "aggregate" else by_stratum_matched
    o = op[args.primary_stratum]
    if o["delta"] is not None:
        print(f"  secondary ({other}-budget reading): FNR base={o['fnr_base']:.3f} "
              f"treat={o['fnr_treat']:.3f} | Δ={o['delta']:.3f} "
              f"[{o['delta_ci95'][0]:.3f}, {o['delta_ci95'][1]:.3f}] "
              f"p={o['p_one_sided']:.4f}")
    for s in STRATA:
        bs = by_stratum_matched[s]
        if bs["n"]:
            print(f"  stratum {s:9s} (matched): n={bs['n']} Δ="
                  f"{bs['delta']:.3f} p={bs['p_one_sided']:.4f} "
                  f"(FNR {bs['fnr_base']:.3f} -> {bs['fnr_treat']:.3f})"
                  if bs["delta"] is not None else
                  f"  stratum {s:9s} (matched): n={bs['n']} (Δ n/a)")
    if exec_stats.get("n_executions"):
        print(f"  execution-level: n={exec_stats['n_executions']} "
              f"exec-FNR {exec_stats['exec_fnr_base']:.3f} -> "
              f"{exec_stats['exec_fnr_treat']:.3f} "
              f"Δ={exec_stats['exec_delta']:.3f} "
              f"p={exec_stats['p_one_sided']:.4f}")
    print(f"achieved FP (τ={TAU_FP:.2f}): {base_name}="
          f"{fp[base_name]['overall']['rate']:.3f} "
          f"{treat_name}={fp[treat_name]['overall']['rate']:.3f}")
    for cond in (base_name, base_name + "@matched-budget", treat_name):
        alloc = fp[cond]["allocation"]
        if alloc["C"] is not None:
            shares = {s: round(v, 3) for s, v in alloc["shares"].items()
                      if v is not None}
            print(f"  FPBC {cond}: C={alloc['C']:.3f} "
                  f"(worst={alloc['worst_stratum']}) shares={shares}")

    report = {
        "dev": dev,
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "split": args.split,
        "base": {"name": base_name, "file": os.path.relpath(args.base, ROOT),
                 "sha256": sha256_file(args.base)},
        "treat": {"name": treat_name,
                  "file": os.path.relpath(args.treat, ROOT),
                  "sha256": sha256_file(args.treat)},
        "pairing": note,
        "config": {"primary_stratum": args.primary_stratum,
                   "primary_population": args.primary_population,
                   "budget": args.budget,
                   "bootstrap": args.bootstrap, "seed": args.seed,
                   "success_delta": SUCCESS_DELTA,
                   "partial_delta": PARTIAL_DELTA, "alpha": ALPHA,
                   "tau_fp": TAU_FP},
        "population": population,
        "budget_matched_operating_point": {
            "base_global_threshold_compliant": t_compliant,
            "per_stratum_thresholds": t_strata,
            "calib_coverage": coverage,
            "note": "baseline re-derived at the single global threshold that "
                    "honours the per-stratum FP ceiling in every stratum "
                    "(max_s t_s), from calibration-split benign events only",
        },
        "counts": {"events": paired["n"], "malicious": int(mal.sum()),
                   "benign": int(ben.sum())},
        "primary": primary,
        "by_stratum": by_stratum,
        "by_stratum_matched_budget": by_stratum_matched,
        "by_technique": by_technique,
        "cluster_robust_primary": {"delta_ci95": [cr_lo, cr_hi],
                                   "n_events": int(prim_mask.sum()),
                                   "note": "execution-clustered bootstrap"},
        "execution_level": exec_stats,
        "end_to_end": e2e,
        "alert_volume": alert_volume,
        "fp": fp,
        "confusion": conf,
        "confusion_ml_layer": conf_ml,
        "prauc": prauc,
        "prauc_ml_layer": prauc_ml,
        "note": ("event-level bootstrap CIs; dev report — exploratory only"
                 if dev else
                 "event-level bootstrap CIs (pre-registered evaluation)"),
        "runtime_s": round(time.time() - t0, 3),
    }

    name = args.name or f"{treat_name}-vs-{base_name}-{args.split}"
    out_path = os.path.join(OUT, f"stats-{name}.report.json")
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"report: {os.path.relpath(out_path, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
