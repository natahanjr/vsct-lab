#!/usr/bin/env python3
"""VSCT analysis — Step 3b: session-grouped feature admission test.

Why this exists
---------------
The week-1 dev corpus exposed a failure mode that the pipeline had **no check
for**: a feature that resolves the *collection session* rather than the
*behaviour*. A tree ensemble can split a continuous such feature at arbitrary
precision, memorise every training session perfectly, and transfer nothing to
unseen sessions. The measured symptom was a train-to-held-out FNR gap of
+0.88 (train FNR 0.007, held-out FNR 0.900) for the temporal/behavioral
condition, against +0.09 for the static condition — i.e. the behavioral
features bought perfect training fit and *no* detection benefit, and they
masked it.

This tool is the guard that was missing. It screens every candidate feature
group with a **session-grouped** protocol:

  * the training split is partitioned into K folds **by session**
    (GroupKFold-style: every event of a session lands in the same fold);
  * for each candidate group G the model is fitted twice per fold — once on
    the static-only baseline, once on static+G — and scored on the held-out
    fold;
  * a group is **ADMITTED** only if it improves the *held-out* FNR. A group
    that lowers the *training* FNR while leaving (or worsening) the held-out
    FNR is **REJECTED** as a session fingerprint.

Outputs
-------
  analysis/out/feature_admission.json    machine-readable verdict per group
  analysis/out/feature_admission.txt     human-readable table

Exit code
---------
  0  every candidate group is either admitted or explicitly rejected-and-removed
  1  a rejected group is still present in the active feature set
  2  the run could not be completed (insufficient data / missing inputs)

Usage
-----
  ~/.venvs/vsct-analysis/bin/python analysis/feature_admission.py \
      --day 2026-10-17 --day 2026-10-18 [--folds 5] [--learner xgb]

This tool is **read-only with respect to the corpus**: it never writes to
`analysis/out/*.ndjson.gz` and never touches the dataset or feature files.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import sys
import time

import numpy as np
import scipy.sparse as sp

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "out")
sys.path.insert(0, HERE)

import features as F  # noqa: E402

XGB_PARAMS = dict(colsample_bytree=0.8, learning_rate=0.1, max_depth=6,
                   n_estimators=300, n_jobs=-1, random_state=42,
                   subsample=0.8, tree_method="hist")
RF_PARAMS = dict(n_estimators=300, n_jobs=1, random_state=42)

# Candidate feature groups screened by this tool. "static" is the always-on
# baseline; the rest are the behavioural groups proposed in pre-registration §5.
CANDIDATE_GROUPS = {
    "temp.count_60": ["temp.count_60"],
    "temp.z_scores": ["temp.z_count", "temp.z_gap"],
    "temp.sequence": [f"temp.seq.{k}" for k in
                      ("n_S", "n_E", "n_F", "SE", "EF", "SF", "SEF")],
    "temp.daypart": [f"temp.daypart={d}" for d in F.DAYPARTS],
    "temp.source_family": [f"temp.src.{f}" for f in F.SOURCE_FAMILIES],
    "temp.group_family": [f"temp.grp.{f}" for f in F.GROUP_FAMILIES],
}


def sha256_file(path: str) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_days(days):
    rows = []
    for day in days:
        path = os.path.join(OUT, f"features-{day}.ndjson.gz")
        if not os.path.exists(path):
            sys.exit(f"missing feature file: {path}")
        with gzip.open(path, "rt") as fh:
            for line in fh:
                rows.append(json.loads(line))
    return rows


def build_matrix(rows, cols_used, wanted_sessions):
    idx = {c: i for i, c in enumerate(cols_used)}
    data, ridx, cidx, ys, sess, strat = [], [], [], [], [], []
    for r in rows:
        s = r.get("session_id")
        if s not in wanted_sessions:
            continue
        for k, v in r.get("features", {}).items():
            j = idx.get(k)
            if j is not None and v != 0.0:
                data.append(v)
                ridx.append(len(ys))
                cidx.append(j)
        ys.append(1 if r.get("status") == "malicious" else 0)
        sess.append(s)
        strat.append(r.get("stratum"))
    X = sp.csr_matrix((data, (ridx, cidx)), shape=(len(ys), len(cols_used)),
                       dtype=np.float32)
    return X, np.array(ys), np.array(sess, dtype=object), np.array(strat,
                                                                  dtype=object)


def make_model(learner):
    if learner == "rf":
        from sklearn.ensemble import RandomForestClassifier
        return RandomForestClassifier(**RF_PARAMS)
    from xgboost import XGBClassifier
    return XGBClassifier(**XGB_PARAMS)


def grouped_folds(sessions: np.ndarray, k: int):
    """GroupKFold-style partition: all events of a session share a fold."""
    uniq = sorted(set(sessions))
    # deterministic, size-balanced assignment: sort by size desc, deal round-robin
    sizes = {s: int((sessions == s).sum()) for s in uniq}
    order = sorted(uniq, key=lambda s: (-sizes[s], s))
    loads = [0] * k
    assign = {}
    for s in order:
        f = min(range(k), key=lambda i: (loads[i], i))
        assign[s] = f
        loads[f] += sizes[s]
    fold_of_event = np.array([assign[s] for s in sessions])
    return fold_of_event, assign


def evaluate_group(X, y, fold_of, learner):
    """Return (train_fnr, heldout_fnr) under the session-grouped folds.

    The operating point is the 95th percentile of the benign training scores
    of each fold, so both arms are compared at the same kind of threshold and
    the metric is a plain false-negative rate.
    """
    n = X.shape[0]
    tr_fnr_num = tr_fnr_den = 0
    ho_fnr_num = ho_fnr_den = 0
    for f in sorted(set(fold_of)):
        te = fold_of == f
        tr = ~te
        if te.sum() == 0 or tr.sum() == 0:
            continue
        if y[tr].sum() == 0 or y[te].sum() == 0:
            continue
        m = make_model(learner)
        m.fit(X[tr], y[tr])
        p = m.predict_proba(X)[:, 1]
        thr = float(np.quantile(p[tr & (y == 0)], 0.95))  # operating point
        for mask, is_train in ((tr, True), (te, False)):
            sel = mask & (y == 1)
            if sel.sum() == 0:
                continue
            miss = float((p[sel] <= thr).sum())
            if is_train:
                tr_fnr_num += miss
                tr_fnr_den += int(sel.sum())
            else:
                ho_fnr_num += miss
                ho_fnr_den += int(sel.sum())
    if tr_fnr_den == 0 or ho_fnr_den == 0:
        return None, None
    return tr_fnr_num / tr_fnr_den, ho_fnr_num / ho_fnr_den


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--day", action="append", required=True,
                    help="day to include (repeatable)")
    ap.add_argument("--split", default="train",
                    help="which split's sessions to use (default: train)")
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--learner", default="xgb", choices=["xgb", "rf"])
    ap.add_argument("--report", default="feature_admission")
    args = ap.parse_args()

    t0 = time.time()
    vocab = json.load(open(os.path.join(OUT, "features.vocab.json")))
    all_cols = F.feature_keys(vocab)
    static_cols = [c for c in all_cols if c.startswith("static.")]

    rows = load_days(args.day)
    # The training split is defined by the Step-4 harness; reuse it from the
    # most recent score export so the screen runs on exactly the sessions the
    # confirmatory model is fitted on.
    import glob
    cands = sorted(glob.glob(os.path.join(OUT, "scores-C1-*.ndjson.gz")),
                   key=os.path.getmtime, reverse=True)
    split_sessions = set()
    for p in cands:
        with gzip.open(p, "rt") as fh:
            for line in fh:
                r = json.loads(line)
                if r.get("split") == args.split:
                    split_sessions.add(r["session_id"])
        if split_sessions:
            print(f"split '{args.split}' sessions taken from "
                  f"{os.path.relpath(p, ROOT)} ({len(split_sessions)} sessions)")
            break
    if not split_sessions:
        split_sessions = {r.get("session_id") for r in rows if r.get("session_id")}
        print(f"no score export found — screening all sessions present "
              f"({len(split_sessions)})")

    X_all, y, sess, strat = build_matrix(rows, all_cols, split_sessions)
    if len(set(sess)) < 2:
        print("not enough sessions to screen features", file=sys.stderr)
        return 2
    fold_of, assign = grouped_folds(sess, args.folds)
    print(f"corpus: {X_all.shape[0]} events, {len(set(sess))} sessions, "
          f"{args.folds} session-grouped folds, learner={args.learner}")
    print(f"fold sizes (sessions): "
          f"{ {f: sum(1 for s, v in assign.items() if v == f) for f in range(args.folds)} }")

    # static-only reference
    idx_static = {c: i for i, c in enumerate(static_cols)}
    keep_static = [i for i, c in enumerate(all_cols) if c in idx_static]
    X_static = X_all[:, keep_static]

    base_tr, base_ho = evaluate_group(X_static, y, fold_of, args.learner)
    print(f"\nbaseline (static.* only): train FNR={base_tr:.4f}  "
          f"held-out FNR={base_ho:.4f}  gap={base_ho - base_tr:+.4f}\n")

    results = {}
    lines = []
    header = (f"{'candidate group':22s} {'train FNR':>10s} {'held-out FNR':>13s} "
              f"{'d(ho)':>8s} {'d(train)':>9s}  verdict")
    lines.append(header)
    lines.append("-" * len(header))
    for gname, gcols in CANDIDATE_GROUPS.items():
        present = [c for c in gcols if c in set(all_cols)]
        if not present:
            continue
        keep = [i for i, c in enumerate(all_cols)
                if c in idx_static or c in set(present)]
        X_g = X_all[:, keep]
        tr, ho = evaluate_group(X_g, y, fold_of, args.learner)
        if tr is None:
            continue
        d_ho = ho - base_ho
        d_tr = tr - base_tr
        # ADMIT: held-out FNR improves. REJECT: only training fit improves
        # (or held-out worsens) -> session-fingerprint signature.
        if d_ho < -0.005:
            verdict = "ADMIT"
        elif d_tr < -0.05 and d_ho >= -0.005:
            verdict = "REJECT (train-only gain)"
        else:
            verdict = "NEUTRAL"
        results[gname] = {
            "train_fnr": round(tr, 4), "heldout_fnr": round(ho, 4),
            "delta_heldout_fnr": round(d_ho, 4),
            "delta_train_fnr": round(d_tr, 4),
            "verdict": verdict, "columns": present,
        }
        lines.append(f"{gname:22s} {tr:10.4f} {ho:13.4f} {d_ho:+8.4f} "
                     f"{d_tr:+9.4f}  {verdict}")

    report = {
        "tool": "feature_admission",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "features_version": F.FEATURES_VERSION,
        "days": args.day,
        "split": args.split,
        "learner": args.learner,
        "folds": args.folds,
        "sessions": sorted(set(sess)),
        "fold_assignment": {s: int(f) for s, f in sorted(assign.items())},
        "n_events": int(X_all.shape[0]),
        "n_sessions": len(set(sess)),
        "static_baseline": {"train_fnr": round(base_tr, 4),
                            "heldout_fnr": round(base_ho, 4),
                            "gap": round(base_ho - base_tr, 4)},
        "groups": results,
        "runtime_s": round(time.time() - t0, 3),
    }
    out_json = os.path.join(OUT, f"{args.report}.json")
    with open(out_json, "w") as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write("\n")
    out_txt = os.path.join(OUT, f"{args.report}.txt")
    with open(out_txt, "w") as f:
        f.write(f"VSCT feature admission test — {report['generated_utc']}\n")
        f.write(f"corpus: {report['n_events']} events, "
                f"{report['n_sessions']} sessions, {args.folds} "
                f"session-grouped folds, learner={args.learner}\n")
        f.write(f"features_version: {F.FEATURES_VERSION}\n\n")
        f.write(f"static baseline: train FNR={base_tr:.4f}  "
                f"held-out FNR={base_ho:.4f}  gap={base_ho - base_tr:+.4f}\n\n")
        f.write("\n".join(lines) + "\n")

    print("\n".join(lines))
    print(f"\nreports: {os.path.relpath(out_json, ROOT)}, "
          f"{os.path.relpath(out_txt, ROOT)}")

    rejected = [g for g, v in results.items()
                if v["verdict"].startswith("REJECT")]
    active_bad = []
    for g in rejected:
        for c in results[g]["columns"]:
            if c in all_cols:
                active_bad.append(c)
    if active_bad:
        print(f"\nFAIL: rejected group(s) still active in the feature set: "
              f"{sorted(set(active_bad))}", file=sys.stderr)
        return 1
    print("\nOK: no rejected group is active in the current feature set.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
