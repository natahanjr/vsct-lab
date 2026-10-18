"""VSCT analysis — Step 5: paired evaluation (Δ, exact McNemar, bootstrap CIs).

Loads two per-event score exports produced by ``analysis/baseline.py
--save-scores`` (``scores-<cond>-<tag>.ndjson.gz``), verifies that both
exports describe the identical event stream, and computes the pre-registered
evaluation (docs/pre-registration.md §8):

  * **Primary endpoint** — relative reduction in the low-volume ML-layer
    FNR: Δ = 1 − FNR_treat(low) / FNR_base(low), at the 5 % false-positive
    budget each condition was calibrated to (nominal matching by design;
    achieved FP rates are reported alongside, no post-hoc tuning — §7).
    Significance: one-sided exact McNemar test (binomial sign test on
    discordant pairs b = base-miss & treat-detect vs c = treat-miss &
    base-detect), plus a 95 % event-level bootstrap CI for Δ.
  * **Verdict** (§8 constants, not adjustable): success when Δ ≥ 50 % and
    p < 0.05; partial when 25 % ≤ Δ < 50 % and p < 0.05; otherwise not
    achieved.
  * **Secondary** — per-stratum Δ/FNR/FP with bootstrap CIs, per-technique
    Δ + p + CI, achieved FP vs the τ_FP = 5 % ceiling (coverage),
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
                 ("doc_id", "y", "stratum", "tech", "score", "alert")}
             for s in days}
    with gzip.open(path, "rt") as f:
        for line in f:
            r = json.loads(line)
            p = parts[r["split"]]
            for k in p:
                p[k].append(r[k])
    out = {}
    for s, p in parts.items():
        out[s] = {
            "doc_id": np.asarray(p["doc_id"], dtype=object),
            "y": np.asarray(p["y"], dtype=np.int8),
            "stratum": np.asarray(p["stratum"], dtype=object),
            "tech": np.asarray(p["tech"], dtype=object),
            "score": np.asarray(p["score"], dtype=np.float64),
            "alert": np.asarray(p["alert"], dtype=bool),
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

    dev = args.split != "test"
    print(f"pair: {treat_name} vs {base_name} | split: {args.split} | "
          f"paired events: {paired['n']} "
          f"(malicious {int(mal.sum())}, benign {int(ben.sum())}) | "
          f"pairing: {note['mode']}")
    if note["mode"] == "join" and note["unmatched"]:
        print(f"  warning: {note['unmatched']} treat-only / "
              f"{note['base_only']} base-only events", file=sys.stderr)

    # per-stratum (primary = the pre-registered primary stratum) + technique
    by_stratum = {}
    for s in STRATA:
        m = mal & (stratum == s)
        by_stratum[s] = compare_subset(fn_base[m], fn_treat[m], rng,
                                       args.bootstrap)
    primary = dict(by_stratum[args.primary_stratum])
    primary["stratum"] = args.primary_stratum
    primary["verdict"] = verdict(primary["delta"], primary["p_one_sided"])
    by_technique = {}
    for t in sorted({t for t in tech[mal] if t}):
        m = mal & (tech == t)
        by_technique[t] = compare_subset(fn_base[m], fn_treat[m], rng,
                                         args.bootstrap)

    # achieved false-positive rates vs the ceiling (coverage)
    fp = {}
    for cond, al in ((base_name, alert_base), (treat_name, alert_treat)):
        entry = {"overall": None, "by_stratum": {}, "tau": TAU_FP}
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
                continue
            rate = float(al[m].mean())
            lo, hi = boot_mean_ci(al[m], rng, args.bootstrap)
            entry["by_stratum"][s] = {"n": n_s, "rate": rate,
                                      "ci95": [lo, hi],
                                      "deviation_from_tau": rate - TAU_FP}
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

    ps = primary
    print(f"primary ({ps['stratum']}): FNR base={ps['fnr_base']:.3f} "
          f"treat={ps['fnr_treat']:.3f} | Δ={ps['delta']:.3f} "
          f"[{ps['delta_ci95'][0]:.3f}, {ps['delta_ci95'][1]:.3f}] | "
          f"McNemar b={ps['mcnemar_b']} c={ps['mcnemar_c']} "
          f"p={ps['p_one_sided']:.4f} | verdict "
          f"{'(dev) ' if dev else ''}{ps['verdict']}"
          if ps["delta"] is not None else "primary: insufficient data")
    for s in STRATA:
        bs = by_stratum[s]
        if bs["n"]:
            print(f"  stratum {s:9s}: n={bs['n']} Δ="
                  f"{bs['delta']:.3f} p={bs['p_one_sided']:.4f} "
                  f"(FNR {bs['fnr_base']:.3f} -> {bs['fnr_treat']:.3f})"
                  if bs["delta"] is not None else
                  f"  stratum {s:9s}: n={bs['n']} (Δ n/a)")
    print(f"achieved FP (τ={TAU_FP:.2f}): {base_name}="
          f"{fp[base_name]['overall']['rate']:.3f} "
          f"{treat_name}={fp[treat_name]['overall']['rate']:.3f}")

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
                   "bootstrap": args.bootstrap, "seed": args.seed,
                   "success_delta": SUCCESS_DELTA,
                   "partial_delta": PARTIAL_DELTA, "alpha": ALPHA,
                   "tau_fp": TAU_FP},
        "counts": {"events": paired["n"], "malicious": int(mal.sum()),
                   "benign": int(ben.sum())},
        "primary": primary,
        "by_stratum": by_stratum,
        "by_technique": by_technique,
        "fp": fp,
        "confusion": conf,
        "prauc": prauc,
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
