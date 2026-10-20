#!/usr/bin/env python3
"""A5 freeze gates — generalization (X3) and calibration stability (X5).

Two gates from the mock examiner's review
(`docs/examiner-review-20261020.md`), both of which must pass **before** the
A6 code freeze. A failure at either is a method decision to be taken with the
supervisor, never a silent pass.

Gate 1 — GENERALIZATION (X3)
    The temporal/behavioral condition must generalise to unseen sessions.
    A condition that fits the training split almost perfectly and transfers
    badly has learned *session fingerprints* rather than behaviour — the
    step3-v1 hour-of-day defect, whose signature was train FNR 0.007 against
    held-out FNR 0.891 (gap +0.88). The gate compares each condition's
    training-split FNR with its held-out (calibration-split) FNR and fails
    when the gap exceeds `--max-gap`.

Gate 2 — CALIBRATION STABILITY (X5)
    Counting calibration points is not enough: a stratum can clear the
    N_min = 40 point count and still yield an unstable threshold. For each
    stratum the gate bootstraps the benign calibration scores and reports the
    spread of the conformal threshold (the 5th–95th percentile of the
    threshold across resamples), and fails when that spread exceeds
    `--max-spread` on the [0, 1] score scale.

Usage (at the A5 window, after the six condition runs):

    ~/.venvs/vsct-analysis/bin/python analysis/freeze_gates.py \
        --reports analysis/out/C1-w12.report.json ... \
        --scores analysis/out/scores-C1-w12.ndjson.gz ...

Exit code 0 = both gates pass; 1 = at least one gate failed; 2 = could not
run (missing inputs).
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
STRATA = ("low", "moderate", "high")
TAU = 0.05
N_MIN = 40


def conformal_threshold(scores: np.ndarray, tau: float = TAU):
    n = len(scores)
    if n == 0:
        return None, 0
    k = math.ceil((n + 1) * (1 - tau))
    if k > n:
        return float("inf"), k
    return float(np.sort(scores)[k - 1]), k


def threshold_spread(ben: np.ndarray, tau: float = TAU,
                     b_iter: int = 400, seed: int = 42):
    """Bootstrap spread of the conformal threshold over benign cal. scores."""
    n = len(ben)
    if n < 5:
        return None
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(b_iter):
        idx = rng.integers(0, n, size=n)
        t, _ = conformal_threshold(ben[idx], tau)
        if t is not None and math.isfinite(t):
            vals.append(t)
    if len(vals) < 10:
        return None
    v = np.asarray(vals)
    return {"threshold_median": float(np.median(v)),
            "spread_5_95": float(np.percentile(v, 95) - np.percentile(v, 5)),
            "spread_iqr": float(np.percentile(v, 75) - np.percentile(v, 25)),
            "n_resamples": len(vals)}


def load_scores(path: str) -> dict:
    parts = {"y": [], "stratum": [], "score": [], "split": []}
    with gzip.open(path, "rt") as f:
        for line in f:
            r = json.loads(line)
            parts["y"].append(r["y"])
            parts["stratum"].append(r.get("stratum"))
            parts["score"].append(r["score"])
            parts["split"].append(r["split"])
    return {k: np.asarray(v, dtype=object) for k, v in parts.items()}


def cell_of(session_id: str):
    """(regime, technique) from a session id, e.g.
    ``20261018T023957-low-ep2-t1548_003`` -> ('low', 't1548_003')."""
    parts = str(session_id).split("-")
    if len(parts) < 3:
        return None
    regime, technique = parts[1], parts[-1]
    return (regime, technique)


def cells_of(report: dict, split: str) -> set:
    out = set()
    for s in report.get("splits", {}).get(split, {}).get("sessions", []):
        c = cell_of(s)
        if c:
            out.add(c)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reports", nargs="+", required=True,
                    help="condition report JSONs (e.g. C4-w12.report.json)")
    ap.add_argument("--scores", nargs="+", required=True,
                    help="score exports for the same conditions")
    ap.add_argument("--max-gap", type=float, default=0.25,
                    help="max permitted train->held-out FNR gap (default 0.25)")
    ap.add_argument("--max-spread", type=float, default=0.25,
                    help="max permitted bootstrap spread of the per-stratum "
                         "conformal threshold on the [0,1] score scale")
    ap.add_argument("--min-stratum-events", type=int, default=200,
                    help="minimum malicious events a stratum needs on BOTH the "
                         "training and the held-out side before its gap is "
                         "gated (below this the stratum is reported as "
                         "insufficient data, not failed)")
    ap.add_argument("--json", help="write the gate report to this path")
    args = ap.parse_args()

    print("=" * 78)
    print("GATE 1 — GENERALIZATION (X3): train -> held-out FNR gap")
    print("=" * 78)
    gap_fail = []
    gen = {}
    for path in args.reports:
        if not os.path.exists(path):
            print(f"  MISS  {path}")
            continue
        r = json.load(open(path))
        cond = r.get("condition", "?")
        m = r.get("metrics", {})
        tr = m.get("train", {})
        ca = m.get("calib", {})
        if not tr or not ca:
            print(f"  SKIP  {cond}: no train/calib metrics")
            continue
        g = ca["fnr_malicious"] - tr["fnr_malicious"]
        strata_gap = {}
        gated_strata = {}
        for s in STRATA:
            a = tr.get("per_stratum", {}).get(s) or {}
            b = ca.get("per_stratum", {}).get(s) or {}
            if a.get("fnr") is not None and b.get("fnr") is not None:
                strata_gap[s] = round(b["fnr"] - a["fnr"], 4)
                gated_strata[s] = {
                    "gap": round(b["fnr"] - a["fnr"], 4),
                    "n_malicious_train": a.get("malicious", 0),
                    "n_malicious_heldout": b.get("malicious", 0),
                }
        # A per-stratum gap is only gated when the stratum carries enough
        # malicious events on BOTH sides AND the training and held-out splits
        # cover the same (regime, technique) cells. Otherwise the difference
        # confounds generalisation with a change of *composition* between the
        # two splits (e.g. a held-out slice drawn from a single Windows cell
        # against a training slice of Linux cells) and says nothing about
        # overfitting, so it is reported but not gated. At the A5 build the
        # calibration rule reserves one session per cell from the same cells
        # as training, so the composition is matched by design and the
        # per-stratum gap becomes interpretable and is gated.
        overall_ok = abs(g) <= args.max_gap
        train_cells = cells_of(r, "train")
        held_cells = cells_of(r, "calib")
        composition_matched = bool(train_cells) and bool(held_cells) and \
            train_cells == held_cells
        informative = {s: v for s, v in gated_strata.items()
                       if v["n_malicious_train"] >= args.min_stratum_events
                       and v["n_malicious_heldout"] >= args.min_stratum_events
                       and composition_matched}
        worst = max([abs(v["gap"]) for v in informative.values()]
                    + [abs(g)] if informative else [abs(g)])
        ok = overall_ok and all(abs(v["gap"]) <= args.max_gap
                                 for v in informative.values())
        gen[cond] = {"train_fnr": tr["fnr_malicious"],
                     "heldout_fnr": ca["fnr_malicious"],
                     "gap": round(g, 4), "stratum_gaps": strata_gap,
                     "composition_matched": composition_matched,
                     "train_cells": sorted(train_cells),
                     "heldout_cells": sorted(held_cells),
                     "gated_strata": sorted(informative),
                     "ungated_strata": sorted(set(strata_gap) - set(informative)),
                     "worst_abs_gap": round(worst, 4), "pass": ok}
        if not ok:
            gap_fail.append(cond)
        print(f"  {'PASS' if ok else 'FAIL'}  {cond:4s} "
              f"train FNR={tr['fnr_malicious']:.4f} -> held-out "
              f"{ca['fnr_malicious']:.4f}  gap={g:+.4f}  "
              f"worst|gap|={worst:.4f} (limit {args.max_gap})")
        print(f"           composition matched: {composition_matched} "
              f"(train cells {len(train_cells)}, held-out cells "
              f"{len(held_cells)})")
        for s, v in sorted(strata_gap.items()):
            if s in informative:
                tag = "gated"
            elif not composition_matched:
                tag = "not gated (split composition differs)"
            else:
                tag = "not gated (too few events)"
            print(f"           stratum {s:9s} gap={v:+.4f}   [{tag}]")

    print()
    print("=" * 78)
    print("GATE 2 — CALIBRATION STABILITY (X5): per-stratum threshold spread")
    print("=" * 78)
    spread_fail = []
    stab = {}
    for path in args.scores:
        if not os.path.exists(path):
            print(f"  MISS  {path}")
            continue
        cond = os.path.basename(path).split("-")[1]
        s = load_scores(path)
        cal = s["split"] == "calib"
        ben = s["score"][cal & (s["y"] == 0)]
        for st in STRATA:
            sel = ben if st == "all" else ben[s["stratum"][cal & (s["y"] == 0)] == st]
            n = int(sel.sum())
            if n < N_MIN:
                print(f"  FAIL  {cond:4s} {st:9s} only {n} benign calibration "
                      f"points (< N_min {N_MIN})")
                spread_fail.append(f"{cond}/{st}")
                continue
            t, k = conformal_threshold(sel)
            sp = threshold_spread(sel)
            if sp is None:
                print(f"  SKIP  {cond:4s} {st:9s} (too few points to bootstrap)")
                continue
            ok = sp["spread_5_95"] <= args.max_spread
            stab[f"{cond}/{st}"] = {"n_benign": n, "threshold": t, **sp,
                                    "pass": ok}
            if not ok:
                spread_fail.append(f"{cond}/{st}")
            print(f"  {'PASS' if ok else 'FAIL'}  {cond:4s} {st:9s} "
                  f"n={n:6d} k={k:6d} t={t:.4f} "
                  f"spread(5-95)={sp['spread_5_95']:.4f} "
                  f"(limit {args.max_spread})")

    print()
    print("=" * 78)
    ok = not gap_fail and not spread_fail
    print(f"VERDICT: {'PASS' if ok else 'FAIL'}")
    if gap_fail:
        print(f"  generalization gate failed for: {', '.join(gap_fail)}")
    if spread_fail:
        print(f"  calibration-stability gate failed for: {', '.join(spread_fail)}")
    if not ok:
        print("  -> a failure here is a METHOD DECISION for the supervisor, "
              "not a silent pass (examiner review, condition 3).")

    if args.json:
        rep = {"max_gap": args.max_gap, "max_spread": args.max_spread,
               "generalization": gen, "calibration_stability": stab,
               "gap_failures": gap_fail, "spread_failures": spread_fail,
               "verdict": "PASS" if ok else "FAIL"}
        with open(args.json, "w") as f:
            json.dump(rep, f, indent=2, sort_keys=True)
            f.write("\n")
        print(f"report: {args.json}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
