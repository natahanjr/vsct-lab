#!/usr/bin/env python3
"""VSCT live scorer — loads a frozen artifact directory and scores events.

The scorer is deliberately tiny and dependency-light: it verifies the model
hash, maps feature dicts onto the frozen column order, scores, and applies the
frozen per-stratum conformal threshold.  It performs **no** fitting and
**no** threshold selection — those are frozen artifacts.

An event alerts iff ``score > threshold`` (strict), matching
``analysis/baseline.py``.  When the event has no stratum (e.g. an endpoint
with no traffic history), the pooled threshold is used and the decision dict
says so.
"""
from __future__ import annotations

import hashlib
import json
import os

import numpy as np
from scipy import sparse


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class Scorer:
    def __init__(self, artifacts_dir: str, verify: bool = True) -> None:
        meta_path = os.path.join(artifacts_dir, "artifacts.json")
        with open(meta_path) as f:
            self.meta = json.load(f)
        model_path = os.path.join(artifacts_dir, "model.joblib")
        if verify:
            got = _sha256(model_path)
            if got != self.meta["model_sha256"]:
                raise RuntimeError(
                    f"model hash mismatch: {got[:16]} != "
                    f"{self.meta['model_sha256'][:16]}")
        import joblib
        self.model = joblib.load(model_path)
        self.learner = self.meta["learner"]
        self.columns = self.meta["columns"]
        self.col_index = {k: j for j, k in enumerate(self.columns)}
        self.thr = self.meta["thresholds"]
        self.strata = self.thr.get("strata") or {}
        self.pooled = self.thr["global"]

    def threshold_for(self, stratum: str | None) -> tuple[float, bool]:
        if stratum in self.strata:
            return float(self.strata[stratum]), True
        return float(self.pooled), False

    def _matrix(self, feats_list: list[dict]) -> sparse.csr_matrix:
        indptr = np.zeros(len(feats_list) + 1, dtype=np.int64)
        idx: list[int] = []
        val: list[float] = []
        for i, feats in enumerate(feats_list):
            for k, v in feats.items():
                j = self.col_index.get(k)
                if j is not None and v:
                    idx.append(j)
                    val.append(float(v))
            indptr[i + 1] = len(idx)
        return sparse.csr_matrix(
            (np.asarray(val, dtype=np.float32),
             np.asarray(idx, dtype=np.int32), indptr),
            shape=(len(feats_list), len(self.columns)))

    def score_events(self, feats_list: list[dict],
                     strata: list[str | None]) -> list[dict]:
        if not feats_list:
            return []
        X = self._matrix(feats_list)
        if self.learner == "iforest":
            scores = -self.model.score_samples(X)
        else:
            scores = self.model.predict_proba(X)[:, 1]
        out = []
        for s, st in zip(scores, strata):
            thr, used = self.threshold_for(st)
            out.append({
                "score": float(s),
                "threshold": thr,
                "stratum": st,
                "stratum_threshold": used,
                "alert": bool(float(s) > thr),
            })
        return out
