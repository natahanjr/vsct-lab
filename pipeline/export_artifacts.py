#!/usr/bin/env python3
"""Export frozen scoring artifacts for the live path (F2).

Fits the same learner / feature set / calibration rule as the confirmatory
condition harness (``analysis/baseline.py``) and writes a self-contained
artifact directory that the live service loads:

    pipeline/artifacts/<tag>-<condition>/
        model.joblib      fitted learner (sklearn / xgboost)
        vocab.json        exact feature vocabulary used at fit time
        artifacts.json    columns, thresholds, hashes, provenance

The export does **not** modify the frozen analysis code.  For the
confirmatory demo it is run **after A6** with the frozen ``--calib-rule
ids:...`` and ``--days`` (weeks 1-2 corpus); the service verifies the hashes
against ``docs/analysis-code.sha256`` before its first scoring call.

Dev use (before A6) is allowed and labelled ``dev``; those artifacts must
never be used for the test-week demo.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "analysis"))
sys.path.insert(0, HERE)

import baseline as B  # noqa: E402
import dataset as D  # noqa: E402
import features as F  # noqa: E402

PARAMS = {"rf": B.RF_PARAMS, "xgb": B.XGB_PARAMS, "iforest": B.IF_PARAMS}


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fit(learner: str, X, y):
    if learner == "rf":
        from sklearn.ensemble import RandomForestClassifier
        m = RandomForestClassifier(**B.RF_PARAMS)
    elif learner == "xgb":
        from xgboost import XGBClassifier
        m = XGBClassifier(**B.XGB_PARAMS)
    elif learner == "iforest":
        from sklearn.ensemble import IsolationForest
        n_ben = int((y == 0).sum())
        if n_ben == 0:
            sys.exit("iforest: no benign training events")
        m = IsolationForest(**B.IF_PARAMS)
        return m.fit(X[y == 0])
    else:
        raise ValueError(learner)
    return m.fit(X, y)


def predict(model, learner: str, X) -> np.ndarray:
    if learner == "iforest":
        return -model.score_samples(X)
    return model.predict_proba(X)[:, 1]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--condition", default="C4",
                    choices=sorted(set(B.CONDITIONS.values())))
    ap.add_argument("--calib-rule", default="last-per-cell")
    ap.add_argument("--days", help="comma list (default: all feature days)")
    ap.add_argument("--tag", default="dev",
                    help="dev | w12 — must be w12 (or the frozen tag) for a "
                         "confirmatory demo")
    ap.add_argument("--out", help="artifact dir (default: pipeline/artifacts/"
                                  "<tag>-<condition>)")
    ap.add_argument("--tau", type=float, default=B.TAU_FP)
    args = ap.parse_args()

    combo = next(k for k, v in B.CONDITIONS.items() if v == args.condition)
    feat_mode, thr_mode, learner = combo
    days = B.feature_days(args.days)
    if not days:
        sys.exit("no feature days")
    vocab = F.load_vocab()
    all_keys = F.feature_keys(vocab)
    prefixes = B.PREFIX[feat_mode]
    cols = [k for k in all_keys if k.startswith(prefixes)]
    col_index = {k: j for j, k in enumerate(cols)}

    _by_id, included, _excluded = D.load_sessions()
    splits = B.select_splits(included, args.calib_rule, "none")
    split_of_session = {}
    for name in ("train", "calib", "test"):
        for s in splits[name]:
            split_of_session[s["session_id"]] = name
    if not splits["train"] or not splits["calib"]:
        sys.exit("empty train/calib split — check --calib-rule")

    print(f"condition {args.condition}: features={feat_mode} "
          f"({len(cols)} cols) learner={learner} threshold={thr_mode} "
          f"| days={days}")
    print(f"  train {len(splits['train'])} sessions, "
          f"calib {len(splits['calib'])} sessions")

    rows, _per_day = B.collect(days, split_of_session, col_index, prefixes)
    Xtr = rows["train"].matrix(len(cols))
    ytr, _, _ = rows["train"].arrays()
    Xca = rows["calib"].matrix(len(cols))
    yca, str_ca, _ = rows["calib"].arrays()

    t0 = time.time()
    model = fit(learner, Xtr, ytr)
    fit_s = time.time() - t0
    cal_scores = predict(model, learner, Xca)
    thr = B.build_thresholds(thr_mode, yca, str_ca, cal_scores, args.tau)
    alerts = cal_scores > B.threshold_vector(thr, str_ca)
    metrics = B.eval_metrics(yca, str_ca, np.array([None] * len(yca)),
                             cal_scores, B.threshold_vector(thr, str_ca))

    out = args.out or os.path.join(HERE, "artifacts",
                                   f"{args.tag}-{args.condition}")
    os.makedirs(out, exist_ok=True)
    model_path = os.path.join(out, "model.joblib")
    import joblib
    joblib.dump(model, model_path, compress=3)
    vocab_path = os.path.join(out, "vocab.json")
    with open(vocab_path, "w") as f:
        json.dump(vocab, f, indent=2, sort_keys=True)
        f.write("\n")

    meta = {
        "artifacts_version": 1,
        "tag": args.tag,
        "condition": args.condition,
        "features": feat_mode,
        "learner": learner,
        "params": PARAMS[learner],
        "threshold_mode": thr_mode,
        "tau": args.tau,
        "calib_rule": args.calib_rule,
        "days": days,
        "columns": cols,
        "thresholds": thr,
        "features_version": F.FEATURES_VERSION,
        "vocab_sha256": sha256_file(vocab_path),
        "model_sha256": sha256_file(model_path),
        "code": {
            "analysis/baseline.py": sha256_file(
                os.path.join(ROOT, "analysis", "baseline.py")),
            "analysis/features.py": sha256_file(
                os.path.join(ROOT, "analysis", "features.py")),
            "pipeline/scorer.py": sha256_file(
                os.path.join(HERE, "scorer.py")),
        },
        "n_train": int(Xtr.shape[0]),
        "n_calib": int(Xca.shape[0]),
        "calib_alerts": int(alerts.sum()),
        "calib_metrics": metrics,
        "fit_seconds": round(fit_s, 3),
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    with open(os.path.join(out, "artifacts.json"), "w") as f:
        json.dump(meta, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"exported {out}")
    print(f"  model sha {meta['model_sha256'][:16]} | vocab "
          f"{meta['vocab_sha256'][:16]} | fit {fit_s:.1f}s")
    print(f"  calib: alerts {int(alerts.sum())}/{len(alerts)} | "
          f"FNR {metrics['fnr_malicious']:.3f} | "
          f"FP {metrics['fp_rate_benign']:.3f} | flags {thr.get('flags')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
