#!/usr/bin/env python3
"""Live volume-stratum tracker (pre-registration §2 semantics).

The stratum is the endpoint's trailing 5-minute event rate:
``low < 2``, ``moderate 2-50``, ``high >= 50`` events/s (analysis/dataset.py
LOW_MAX / HIGH_MIN).  The live path computes it from the stream itself — it
never reads the dataset's offline ``stratum`` field.  Ties at the boundary
are counted by arrival order (the offline builder counts all same-timestamp
events via bisect); the difference is immaterial and is measured, not hidden.
"""
from __future__ import annotations

from collections import defaultdict, deque

WINDOW_MS = 300_000
LOW_MAX = 2.0
HIGH_MIN = 50.0


class StratumTracker:
    def __init__(self) -> None:
        self.events: dict[str, deque] = defaultdict(deque)

    def update(self, agent: str, ts_ms: int) -> tuple[str, float]:
        dq = self.events[agent]
        dq.append(ts_ms)
        cutoff = ts_ms - WINDOW_MS
        while dq and dq[0] <= cutoff:
            dq.popleft()
        eps = len(dq) / (WINDOW_MS / 1000.0)
        if eps < LOW_MAX:
            return "low", eps
        if eps >= HIGH_MIN:
            return "high", eps
        return "moderate", eps

    def flush_agent(self, agent: str) -> None:
        self.events.pop(agent, None)
