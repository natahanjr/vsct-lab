"""VSCT analysis — Step 4: condition harness (train -> calibrate -> score).

Implements the pre-registered evaluation protocol (docs/pre-registration.md
§4-§8) for the five confirmatory conditions plus the comparator:

    C1  static  + global   + RandomForest     (replication)
    C2  static  + stratum  + RandomForest     (calibration effect, C2 vs C1)
    C3  all     + global   + XGBoost          (temporal features, C3 vs C5)
    C4  all     + stratum  + XGBoost          (proposed framework)
    C5  static  + global   + XGBoost          (learner control, C5 vs C3)
    IF  static  + global   + IsolationForest  (unsupervised comparator)

Machine-checkable protocol choices:

  * Splits (§7) are session-level and disjoint. Training = included sessions
    minus the calibration slice minus the test slice; calibration = the
    stratified slice chosen by --calib-rule; test = the confirmatory week
    (--test-rule, scored once after the code freeze). Default calibration
    rule is ``last-per-cell`` over (technique, regime, agent); cells with a
    single session stay in training. Early in collection (no cell has >= 2
    sessions) it falls back to the last session per regime and says so.
    The final calibration rule is frozen before the test week.
  * Thresholds (§6): finite-sample split-conformal at the tau = 5 %
    false-positive ceiling, computed on *benign calibration* scores:
    t = the ceil((n + 1)(1 - tau))-th smallest benign score — global, or
    per volume stratum for the VSCT conditions. Events alert iff
    score > t (strict). Strata with < N_min = 40 benign calibration points
    shrink to the pooled threshold and are flagged in the report.
  * Endpoints (§8) as event-level rates: ML-layer FNR = fraction of
    malicious events not alerted; FP rate = fraction of benign events
    alerted; both reported overall, per volume stratum, and FNR also per
    technique. Paired analysis (vs C1) is a later step on the same stream.
  * Event scope: events inside included sessions with status in
    {benign, malicious}. Pre-collection and excluded-session events never
    enter any split. Benign events outside session windows are out of scope
    for this harness (noted for the freeze review).

Dev mode: with no test rule the report is flagged ``dev: true`` and metrics
are harness checks on the partial corpus — not confirmatory results.

Run:
    python3 analysis/baseline.py                       # C1, all days
    python3 analysis/baseline.py --threshold stratum   # C2 mechanics
    python3 analysis/baseline.py --learner xgb --features all
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import os
import sys
import time

import numpy as np
from scipy import sparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dataset as D  # noqa: E402  (session inclusion rule + label loaders)
import features as F  # noqa: E402  (vocabulary + frozen feature-key space)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "analysis", "out")

TAU_FP = 0.05  # pre-registration §6 false-positive ceiling
N_MIN = 40     # pre-registration §6 small-stratum threshold (2 / tau)

PREFIX = {"static": ("static.",), "all": ("static.", "temp.")}

# Frozen learner parameters (pre-registration §5: frozen at approval; the
# pipeline-freeze pass locks these exact values into the code hash).
# RF/IF are single-threaded for bitwise-reproducible score exports: with
# n_jobs=-1 sklearn reduction order can vary at machine epsilon (decisions
# identical, bytes not). XGBoost `hist` is thread-deterministic (verified
# byte-identical re-run), so it keeps n_jobs=-1.
# VSCT_RF_NJOBS overrides the thread count for exploratory-only reruns; the
# default of 1 keeps the frozen, byte-reproducible confirmatory behaviour.
RF_PARAMS = {"n_estimators": 300, "random_state": 42,
             "n_jobs": int(os.environ.get("VSCT_RF_NJOBS", "1"))}
XGB_PARAMS = {"n_estimators": 300, "max_depth": 6, "learning_rate": 0.1,
              "subsample": 0.8, "colsample_bytree": 0.8,
              "tree_method": "hist", "random_state": 42, "n_jobs": -1}
IF_PARAMS = {"n_estimators": 300, "random_state": 42, "n_jobs": 1}

CONDITIONS = {
    ("static", "global", "rf"): "C1",
    ("static", "stratum", "rf"): "C2",
    ("all", "global", "xgb"): "C3",
    ("all", "stratum", "xgb"): "C4",
    ("static", "global", "xgb"): "C5",
    ("static", "global", "iforest"): "IF",
}

STRATA = ("low", "moderate", "high")


# ----------------------------------------------------------------- helpers

def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def feature_days(days_arg: str | None) -> list[str]:
    days = sorted(f[len("features-"):-len(".ndjson.gz")]
                  for f in os.listdir(OUT)
                  if f.startswith("features-") and f.endswith(".ndjson.gz"))
    if days_arg:
        want = [d.strip() for d in days_arg.split(",") if d.strip()]
        missing = [d for d in want if d not in days]
        if missing:
            sys.exit(f"no features file for day(s): {','.join(missing)}")
        days = want
    return days


def frac(num, den):
    return None if den == 0 else float(num) / den


def is_linux_session(s: dict) -> bool:
    """True for the Linux endpoints in the final 26-Oct proposal scope.

    The testbed's Linux agents are ``ubuntu-ep-1`` and ``ubuntu-ep-2``; the
    Windows agent is ``win-ep-1``.  The final proposal (§1.6, §3.2) restricts
    the confirmatory corpus to Linux endpoints, so this predicate is the
    single place where that scope decision is applied.
    """
    ep = str(s.get("endpoint") or s.get("agent") or "").lower()
    return ep.startswith("ubuntu-") or ep.startswith("linux")


def filter_sessions(included: list[dict], linux_only: bool) -> list[dict]:
    """Apply the confirmatory-scope session filter (Linux-only when set)."""
    if not linux_only:
        return included
    return [s for s in included if is_linux_session(s)]


def thr_json(t):
    if t is None:
        return None
    if math.isinf(t):
        return "inf"
    return t


# ------------------------------------------------------------ split rules

def parse_rule(rule: str) -> tuple[str, dict]:
    if rule in ("", "none"):
        return "none", {}
    if rule == "all":
        return "all", {}
    if rule.startswith("ids:"):
        ids = [x.strip() for x in rule[4:].split(",") if x.strip()]
        if not ids:
            raise ValueError("empty ids list")
        return "ids", {"ids": ids}
    if rule.startswith("last-per-cell"):
        fields = (rule.split(":", 1)[1].split(",") if ":" in rule
                  else ["technique", "regime", "agent"])
        return "last-per-cell", {"fields": [f.strip() for f in fields if f.strip()]}
    raise ValueError(f"unrecognized rule: {rule!r}")


def apply_rule(rule: str, candidates: list[dict]) -> tuple[list[dict], dict]:
    kind, opt = parse_rule(rule)
    if kind == "none":
        return [], {"rule": rule}
    if kind == "all":
        return list(candidates), {"rule": rule}
    if kind == "ids":
        want = set(opt["ids"])
        got = [s for s in candidates if s["session_id"] in want]
        missing = sorted(want - {s["session_id"] for s in got})
        if missing:
            sys.exit(f"rule ids: unknown or unavailable session(s): "
                     f"{','.join(missing)}")
        return got, {"rule": rule, "picked": [s["session_id"] for s in got]}
    # last-per-cell: per group, the single last session goes to calibration
    fields = opt["fields"]
    groups: dict[tuple, list[dict]] = {}
    for s in candidates:
        key = tuple(str(s.get(f)) for f in fields)
        groups.setdefault(key, []).append(s)
    picked, skipped = [], []
    for key in sorted(groups):
        members = sorted(groups[key], key=lambda s: s["_start_ms"] or 0)
        if len(members) >= 2:
            picked.append(members[-1])
        else:
            skipped.append([f"{f}={v}" for f, v in zip(fields, key)])
    picked.sort(key=lambda s: s["_start_ms"] or 0)
    info = {"rule": rule, "fields": fields,
            "picked": [s["session_id"] for s in picked],
            "skipped_singleton_cells": skipped}
    return picked, info


def select_splits(included: list[dict], calib_rule: str,
                  test_rule: str) -> dict:
    """Reserve calibration first, then test, then all remaining = training."""
    calib, calib_info = apply_rule(calib_rule, included)
    if not calib and calib_rule.startswith("last-per-cell") and included:
        calib, calib_info = apply_rule("last-per-cell:regime", included)
        calib_info["fallback"] = ("no cell had >= 2 sessions; "
                                  "used last-per-regime")
    calib_ids = {s["session_id"] for s in calib}
    rest = [s for s in included if s["session_id"] not in calib_ids]
    test, test_info = apply_rule(test_rule, rest)
    test_ids = {s["session_id"] for s in test}
    train = [s for s in rest if s["session_id"] not in test_ids]
    return {"train": train, "calib": calib, "test": test,
            "_info": {"calib": calib_info, "test": test_info}}


# --------------------------------------------------------- matrix building

class SplitRows:
    """Accumulates a scipy CSR matrix + event metadata for one split."""

    def __init__(self):
        self.I: list[int] = []
        self.V: list[float] = []
        self.counts: list[int] = []
        self.y: list[int] = []
        self.stratum: list[str | None] = []
        self.tech: list[str | None] = []
        self.agent: list[str | None] = []
        self.sid: list[str | None] = []
        self.doc_id: list[str | None] = []
        self.exec_id: list[str | None] = []
        self.rule_level: list[int] = []
        self.unknown_keys = 0

    def add(self, rec: dict, col_index: dict[str, int], prefixes: tuple) -> None:
        feats = rec.get("features") or {}
        idx, vals = [], []
        for k, v in feats.items():
            j = col_index.get(k)
            if j is not None:
                idx.append(j)
                vals.append(v)
            elif k.startswith(prefixes):
                self.unknown_keys += 1  # in-prefix key outside the vocab space
        self.I.extend(idx)
        self.V.extend(vals)
        self.counts.append(len(idx))
        self.y.append(1 if rec.get("status") == "malicious" else 0)
        self.stratum.append(rec.get("stratum"))
        t = rec.get("techniques") or []
        self.tech.append(t[0] if t else None)
        self.agent.append(rec.get("agent"))
        self.sid.append(rec.get("session_id"))
        self.doc_id.append(rec.get("doc_id"))
        # primary execution id (events may carry several; the first is the
        # orchestrator's own execution label) — the clustering unit for the
        # execution-level secondary of pre-registration §8 / thesis §3.8.
        ex = rec.get("exec_ids") or []
        self.exec_id.append(ex[0] if ex else None)
        # rule severity as emitted by Wazuh: rule_level == 0 means the event
        # never matched a detection rule (a rule-stage miss) — needed for the
        # end-to-end false-negative secondary.
        self.rule_level.append(int(rec.get("rule_level") or 0))

    def empty(self) -> bool:
        return not self.counts

    def matrix(self, ncols: int) -> sparse.csr_matrix:
        indptr = np.zeros(len(self.counts) + 1, dtype=np.int64)
        np.cumsum(self.counts, out=indptr[1:])
        return sparse.csr_matrix(
            (np.asarray(self.V, dtype=np.float32),
             np.asarray(self.I, dtype=np.int32), indptr),
            shape=(len(self.counts), ncols))

    def arrays(self):
        return (np.asarray(self.y, dtype=np.int8),
                np.asarray(self.stratum, dtype=object),
                np.asarray(self.tech, dtype=object))


def excluded_train_docs(days: list[str], split_of_session: dict[str, str],
                        entities: set[str]) -> set[str]:
    """doc_ids of training-split events belonging to the given resolved users.

    Used by the exploratory entity-held-out check: the model never sees the
    named accounts during training, so detection of their test events cannot
    come from memorising the entity.
    """
    docs: set[str] = set()
    for day in days:
        path = os.path.join(OUT, f"dataset-{day}.ndjson.gz")
        if not os.path.exists(path):
            continue
        with gzip.open(path, "rt") as f:
            for line in f:
                r = json.loads(line)
                if split_of_session.get(r.get("session_id")) != "train":
                    continue
                if F.resolve_user(r) in entities:
                    docs.add(r["doc_id"])
    return docs


def collect(days: list[str], split_of_session: dict[str, str],
            col_index: dict[str, int], prefixes: tuple,
            exclude_train: set[str] | None = None) -> tuple[dict, dict]:
    splits = {name: SplitRows() for name in ("train", "calib", "test")}
    per_day = {}
    skip = exclude_train or set()
    for day in days:
        path = os.path.join(OUT, f"features-{day}.ndjson.gz")
        n = 0
        with gzip.open(path, "rt") as f:
            for line in f:
                r = json.loads(line)
                n += 1
                name = split_of_session.get(r.get("session_id"))
                if name is None or r.get("status") not in ("benign", "malicious"):
                    continue
                if name == "train" and r.get("doc_id") in skip:
                    continue
                splits[name].add(r, col_index, prefixes)
        per_day[day] = n
    return splits, per_day


# ------------------------------------------------------- train / calibrate

def fit_score(learner: str, Xtr, ytr, others: dict):
    """Fit the learner on the training split; score every split in others.

    Returns (scores: dict name->1-D array, params: dict, fit_seconds: float).
    """
    t0 = time.time()
    if learner == "rf":
        from sklearn.ensemble import RandomForestClassifier
        model = RandomForestClassifier(**RF_PARAMS)
        model.fit(Xtr, ytr)
        params = RF_PARAMS
    elif learner == "xgb":
        from xgboost import XGBClassifier
        model = XGBClassifier(**XGB_PARAMS)
        model.fit(Xtr, ytr)
        params = XGB_PARAMS
    elif learner == "iforest":
        from sklearn.ensemble import IsolationForest
        n_ben = int((ytr == 0).sum())
        if n_ben == 0:
            sys.exit("iforest: no benign training events to fit on")
        model = IsolationForest(**IF_PARAMS)
        model.fit(Xtr[ytr == 0])  # unsupervised: benign training events
        params = IF_PARAMS
    else:
        raise ValueError(learner)
    fit_s = time.time() - t0

    scores = {}
    for name, X in others.items():
        if learner == "iforest":
            scores[name] = -model.score_samples(X)  # higher = more anomalous
        else:
            scores[name] = model.predict_proba(X)[:, 1]
    return scores, params, fit_s


def conformal_threshold(scores: np.ndarray, tau: float):
    """Finite-sample split-conformal threshold (pre-registration §6)."""
    n = len(scores)
    if n == 0:
        return None, 0
    k = math.ceil((n + 1) * (1 - tau))
    if k > n:
        return math.inf, k
    s = np.sort(scores)
    return float(s[k - 1]), k


def build_thresholds(kind: str, y: np.ndarray, stratum: np.ndarray,
                     scores: np.ndarray, tau: float,
                     tau_shrink: float = 1.0) -> dict:
    ben = y == 0
    tau_eff = tau * tau_shrink
    t_global, k_global = conformal_threshold(scores[ben], tau_eff)
    out = {"kind": kind, "tau": tau, "tau_eff": tau_eff,
           "tau_shrink": tau_shrink, "n_min": N_MIN,
           "n_benign_calib": int(ben.sum()),
           "global": t_global, "global_k": k_global}
    if kind == "global":
        return out
    thresholds, flags = {}, []
    for s in STRATA:
        sel = ben & (stratum == s)
        n_s = int(sel.sum())
        if n_s == 0:
            t_s, flag = t_global, f"{s}:no_calib_points->global"
        elif n_s < N_MIN:
            t_s, flag = t_global, f"{s}:n={n_s}<{N_MIN}->global"
        else:
            t_s, _ = conformal_threshold(scores[sel], tau_eff)
            # Never allow a per-stratum threshold to be looser than the
            # pooled global threshold: a stratum must not consume more than
            # its share of the aggregate FP budget.
            if t_s < t_global:
                t_s, flag = t_global, f"{s}:{t_s:.4f}<global:{t_global:.4f}->global"
            else:
                flag = None
        thresholds[s] = t_s
        if flag:
            flags.append(flag)
    out["strata"] = thresholds
    out["flags"] = flags
    return out


def threshold_vector(thr: dict, stratum: np.ndarray) -> np.ndarray:
    if thr["kind"] == "global" or not thr.get("strata"):
        return np.full(len(stratum), thr["global"], dtype=np.float64)
    m, pool = thr["strata"], thr["global"]
    return np.array([m.get(s, pool) for s in stratum], dtype=np.float64)


# ----------------------------------------------------------------- metrics

def eval_metrics(y: np.ndarray, stratum: np.ndarray, tech: np.ndarray,
                 scores: np.ndarray, thr_v: np.ndarray) -> dict:
    alert = scores > thr_v
    mal, ben = y == 1, y == 0
    out = {
        "events": int(len(y)),
        "malicious": int(mal.sum()),
        "benign": int(ben.sum()),
        "alerts": int(alert.sum()),
        "fnr_malicious": frac(int((~alert[mal]).sum()), int(mal.sum())),
        "fp_rate_benign": frac(int(alert[ben].sum()), int(ben.sum())),
        "tp": int((alert & mal).sum()),
        "fp": int((alert & ben).sum()),
        "fn": int((~alert & mal).sum()),
        "tn": int((~alert & ben).sum()),
    }
    per_stratum = {}
    for s in STRATA:
        sm, sb = mal & (stratum == s), ben & (stratum == s)
        per_stratum[s] = {
            "malicious": int(sm.sum()),
            "fnr": frac(int((~alert[sm]).sum()), int(sm.sum())),
            "benign": int(sb.sum()),
            "fp_rate": frac(int(alert[sb].sum()), int(sb.sum())),
        }
    out["per_stratum"] = per_stratum
    per_tech = {}
    for t in sorted({t for t in tech[mal] if t}):
        m = mal & (tech == t)
        per_tech[t] = {
            "malicious": int(m.sum()),
            "fnr": frac(int((~alert[m]).sum()), int(m.sum())),
        }
    out["per_technique"] = per_tech
    return out


def write_scores(path: str, split_rows: dict, scores: dict,
                 alerts: dict) -> int:
    """Export per-event scores + decisions for the Step-5 pairing.

    One JSON line per scored event, in deterministic split/collection order:
    doc_id, split, y, stratum, tech, agent, session_id, exec_id, rule_level,
    score, alert.
    gzip mtime=0 + sorted keys -> byte-identical on re-run.
    """
    n = 0
    tmp = path + ".tmp"
    with open(tmp, "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
            for split in ("train", "calib", "test"):
                if split not in scores:
                    continue
                rows, sc, al = split_rows[split], scores[split], alerts[split]
                for i in range(len(rows.counts)):
                    rec = {"doc_id": rows.doc_id[i], "split": split,
                           "y": rows.y[i], "stratum": rows.stratum[i],
                           "tech": rows.tech[i], "agent": rows.agent[i],
                           "session_id": rows.sid[i],
                           "exec_id": rows.exec_id[i],
                           "rule_level": rows.rule_level[i],
                           "score": float(sc[i]), "alert": int(al[i])}
                    gz.write(json.dumps(rec, sort_keys=True,
                                        separators=(",", ":")).encode() + b"\n")
                    n += 1
    os.replace(tmp, path)
    return n


# -------------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--features", choices=["static", "all"], default="static")
    ap.add_argument("--threshold", choices=["global", "stratum"],
                    default="global")
    ap.add_argument("--learner", choices=["rf", "xgb", "iforest"], default="rf")
    ap.add_argument("--tau", type=float, default=TAU_FP)
    ap.add_argument("--tau-shrink", type=float, default=1.0,
                    help="shrink factor applied to tau before conformal "
                         "threshold calibration (1.0 = no shrinkage; "
                         "values < 1.0 build in conservatism for expected "
                         "calibration-to-test distribution shift)")
    ap.add_argument("--calib-rule", default="last-per-cell",
                    help="none | all | ids:s1,s2 | last-per-cell[:fields]")
    ap.add_argument("--test-rule", default="none",
                    help="same syntax as --calib-rule; unset => dev mode")
    ap.add_argument("--days", help="comma list (default: all feature days)")
    ap.add_argument("--linux-only", action="store_true",
                    help="restrict included sessions to Linux endpoints "
                         "(final 26-Oct proposal §1.6/§3.2); Windows sessions "
                         "are excluded from train/calib/test")
    ap.add_argument("--tag", default="dev", help="report filename tag")
    ap.add_argument("--exclude-train-entities", default="",
                    help="comma list of resolved users to drop from the "
                         "training split only (exploratory entity-held-out "
                         "check)")
    ap.add_argument("--save-scores", action="store_true",
                    help="also export per-event scores/decisions for the "
                         "Step-5 paired evaluation (scores-<cond>-<tag>"
                         ".ndjson.gz)")
    args = ap.parse_args()

    combo = (args.features, args.threshold, args.learner)
    cond = CONDITIONS.get(combo, "X")
    if cond == "X":
        print(f"warning: off-protocol combination {combo}", file=sys.stderr)

    days = feature_days(args.days)
    if not days:
        sys.exit("no features days found; run analysis/features.py first")
    vocab = F.load_vocab()
    all_keys = F.feature_keys(vocab)
    prefixes = PREFIX[args.features]
    cols = [k for k in all_keys if k.startswith(prefixes)]
    col_index = {k: j for j, k in enumerate(cols)}

    _by_id, included, _excluded = D.load_sessions()
    if not included:
        sys.exit("no included sessions yet")
    n_all = len(included)
    included = filter_sessions(included, args.linux_only)
    if args.linux_only:
        print(f"linux-only scope: {len(included)}/{n_all} included "
              f"session(s); Windows sessions excluded")
    if not included:
        sys.exit("no included Linux sessions after --linux-only filter")
    splits_sessions = select_splits(included, args.calib_rule, args.test_rule)
    if not splits_sessions["calib"]:
        sys.exit("calibration split is empty (check --calib-rule)")
    if not splits_sessions["train"]:
        sys.exit("training split is empty (check --calib-rule)")
    split_of_session = {}
    for name in ("train", "calib", "test"):
        for s in splits_sessions[name]:
            split_of_session[s["session_id"]] = name

    dev = not splits_sessions["test"]
    print(f"condition {cond} | features={args.features} "
          f"({len(cols)} columns) | learner={args.learner} "
          f"| threshold={args.threshold} | tau={args.tau}")
    for name in ("train", "calib", "test"):
        ses = splits_sessions[name]
        ids = ", ".join(s["session_id"] for s in ses) or "(empty)"
        print(f"  {name:5s}: {len(ses)} sessions: {ids}")
    fb = splits_sessions["_info"]["calib"].get("fallback")
    if fb:
        print(f"  calib rule note: {fb}")
    if dev:
        print("  dev mode: no test split configured — harness check only")

    t0 = time.time()
    exclude_train: set[str] = set()
    if args.exclude_train_entities:
        ents = {e.strip() for e in args.exclude_train_entities.split(",") if e.strip()}
        exclude_train = excluded_train_docs(days, split_of_session, ents)
        print(f"  entity-held-out: dropping {len(exclude_train)} training "
              f"event(s) from {sorted(ents)}")
    split_rows, per_day_events = collect(
        days, split_of_session, col_index, prefixes, exclude_train)
    load_s = time.time() - t0

    for name, rows in split_rows.items():
        if rows.unknown_keys:
            print(f"  warning: {name}: {rows.unknown_keys} feature keys "
                  f"outside the vocab space", file=sys.stderr)

    Xtr = split_rows["train"].matrix(len(cols))
    ytr, str_tr, _ = split_rows["train"].arrays()
    others = {"train": Xtr}
    for name in ("calib", "test"):
        if not split_rows[name].empty():
            others[name] = split_rows[name].matrix(len(cols))
    scores, params, fit_s = fit_score(args.learner, Xtr, ytr, others)

    t0 = time.time()
    y_cal, str_cal, _ = split_rows["calib"].arrays()
    if int((y_cal == 0).sum()) == 0:
        sys.exit("no benign calibration events — cannot calibrate thresholds")
    thresholds = build_thresholds(args.threshold, y_cal, str_cal,
                                  scores["calib"], args.tau,
                                  tau_shrink=args.tau_shrink)
    metrics, alerts = {}, {}
    for name in ("train", "calib", "test"):
        if name not in scores:
            continue
        y, stratum, tech = split_rows[name].arrays()
        thr_v = threshold_vector(thresholds, stratum)
        alerts[name] = scores[name] > thr_v
        metrics[name] = eval_metrics(y, stratum, tech, scores[name], thr_v)
    eval_s = time.time() - t0

    def fmt(x):
        return "n/a" if x is None else f"{x:.3f}"

    for name, m in metrics.items():
        ps = m["per_stratum"]
        pt = " ".join(f"{t}={fmt(v['fnr'])}"
                      for t, v in sorted(m["per_technique"].items()))
        print(f"  {name:5s}: n={m['events']} mal={m['malicious']} "
              f"FNR={fmt(m['fnr_malicious'])} "
              f"(low={fmt(ps['low']['fnr'])} "
              f"mod={fmt(ps['moderate']['fnr'])} "
              f"high={fmt(ps['high']['fnr'])}) "
              f"FP={fmt(m['fp_rate_benign'])}" + (f" | {pt}" if pt else ""))

    rel = lambda p: os.path.relpath(p, ROOT)  # noqa: E731
    report = {
        "condition": cond,
        "dev": dev,
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "config": {
            "features": args.features, "threshold": args.threshold,
            "learner": args.learner, "tau": args.tau, "n_min": N_MIN,
            "calib_rule": args.calib_rule, "test_rule": args.test_rule,
            "days": days, "tag": args.tag, "params": params,
            "linux_only": args.linux_only,
        },
        "inputs": {
            "vocab": {"file": rel(F.VOCAB_FILE),
                      "sha256": sha256_file(F.VOCAB_FILE),
                      "total_keys": len(all_keys),
                      "columns_used": len(cols)},
            "days": {day: {"file": rel(os.path.join(OUT, f"features-{day}.ndjson.gz")),
                           "sha256": sha256_file(os.path.join(OUT, f"features-{day}.ndjson.gz")),
                           "events_in_file": per_day_events[day]}
                     for day in days},
        },
        "splits": {
            name: {
                "sessions": [s["session_id"] for s in splits_sessions[name]],
                "events": int(len(rows.counts)),
                "malicious": int(np.asarray(rows.y, dtype=np.int8).sum())
                if rows.counts else 0,
                "benign": (int(len(rows.counts))
                           - int(np.asarray(rows.y, dtype=np.int8).sum()))
                if rows.counts else 0,
                "unknown_feature_keys": rows.unknown_keys,
            }
            for name, rows in split_rows.items()
        },
        "thresholds": {
            "kind": thresholds["kind"],
            "tau": thresholds["tau"],
            "tau_eff": thresholds.get("tau_eff", thresholds["tau"]),
            "tau_shrink": thresholds.get("tau_shrink", 1.0),
            "n_benign_calib": thresholds["n_benign_calib"],
            "global": thr_json(thresholds["global"]),
            "global_k": thresholds["global_k"],
            **({"strata": {s: thr_json(t) for s, t in
                           thresholds["strata"].items()},
                "flags": thresholds["flags"]}
               if "strata" in thresholds else {}),
        },
        "metrics": metrics,
        "runtime_s": {"load": round(load_s, 3), "fit": round(fit_s, 3),
                      "evaluate": round(eval_s, 3)},
    }

    if args.save_scores:
        sc_path = os.path.join(OUT, f"scores-{cond}-{args.tag}.ndjson.gz")
        n_rows = write_scores(sc_path, split_rows, scores, alerts)
        report["scores_file"] = {"file": rel(sc_path),
                                 "sha256": sha256_file(sc_path),
                                 "events": n_rows}
        print(f"scores: {rel(sc_path)} ({n_rows} events)")

    out_path = os.path.join(OUT, f"{cond}-{args.tag}.report.json")
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"report: {rel(out_path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
