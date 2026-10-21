#!/usr/bin/env python3
"""Live VSCT scoring service (F2, Option C).

Flow (all additive; the Wazuh manager is never modified):

    publisher / indexer poller  --XADD-->  Redis Streams  --XREADGROUP-->
        VSCT service: parse alert -> streaming features -> frozen scorer
        -> calibrated decision + ATT&CK enrichment -> indexer write-back

The service loads **frozen artifacts only** (model + vocabulary + thresholds)
and verifies the model hash before the first scoring call.  It never fits,
never selects thresholds, and never reads labels.

Usage (demo):
    # terminal A
    python pipeline/service.py --artifacts pipeline/artifacts/dev-C4 \
        --idle-exit 20 --out /tmp/vsct-enriched.ndjson
    # terminal B
    python pipeline/publish.py --day 2026-10-18 \
        --session 20261018T040847-low-win1-t1548_002 --pre 600 --rate 50
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "analysis"))
sys.path.insert(0, HERE)

import features as F  # noqa: E402
from live_features import LiveFeatureBuilder  # noqa: E402
from scorer import Scorer  # noqa: E402
from stratum import StratumTracker  # noqa: E402
from writeback import IndexerWriter  # noqa: E402

STREAM = "vsct:alerts"
GROUP = "vsct-scorer"


class Service:
    def __init__(self, artifacts: str, redis_url: str, writeback: bool,
                 out: str | None, batch: int = 200) -> None:
        import redis
        self.r = redis.Redis.from_url(redis_url, decode_responses=True)
        self.sc = Scorer(artifacts)
        self.builder = LiveFeatureBuilder(F.load_vocab())
        self.tracker = StratumTracker()
        self.writer = IndexerWriter() if writeback else None
        self.out = open(out, "w") if out else None
        self.batch = batch
        self.n_in = self.n_out = self.n_alert = 0
        self.n_written = 0
        self.lat: list[float] = []
        self.e2e: list[float] = []
        try:
            self.r.xgroup_create(STREAM, GROUP, id="0", mkstream=True)
        except Exception as exc:  # BUSYGROUP is fine
            if "BUSYGROUP" not in str(exc):
                raise

    def _emit(self, evs: list[dict]) -> None:
        if not evs:
            return
        t0 = time.perf_counter()
        scored = self.sc.score_events(
            [ev["features"] for ev in evs],
            [ev["rec"].get("vsct_stratum") for ev in evs])
        self.lat.append((time.perf_counter() - t0) * 1000.0 / len(evs))
        docs = []
        now_ms = time.time() * 1000.0
        for ev, s in zip(evs, scored):
            rec = ev["rec"]
            # never carry ground-truth labels into the live output: status /
            # techniques / exec_ids / the offline stratum are dataset-side
            # annotations, not pipeline inputs.
            doc = {k: v for k, v in rec.items()
                   if k not in ("features", "vsct_stratum", "vsct_eps",
                                "status", "techniques", "exec_ids",
                                "stratum")}
            doc["vsct"] = {
                "score": s["score"],
                "alert": s["alert"],
                "threshold": s["threshold"],
                "stratum": s["stratum"],
                "stratum_threshold": s["stratum_threshold"],
                "eps": rec.get("vsct_eps"),
                "model": self.sc.meta["tag"],
                "condition": self.sc.meta["condition"],
            }
            pub = doc.pop("published_ms", None)
            if pub:
                self.e2e.append(now_ms - float(pub))
            docs.append(doc)
            self.n_alert += int(s["alert"])
            self.n_out += 1
        if self.out:
            for d in docs:
                self.out.write(json.dumps(d, sort_keys=True) + "\n")
            self.out.flush()
        if self.writer:
            res = self.writer.bulk(docs)
            self.n_written += len(docs)
            if res.get("errors"):
                print("write-back bulk had item errors", file=sys.stderr)

    def _summary(self) -> None:
        lat = sorted(self.lat)
        e2e = sorted(self.e2e)
        p95 = lat[int(0.95 * (len(lat) - 1))] if lat else 0.0
        p95e = e2e[int(0.95 * (len(e2e) - 1))] if e2e else 0.0
        print(f"in {self.n_in} | emitted {self.n_out} | alerts {self.n_alert} "
              f"| written {self.n_written} | scoring p95 {p95:.2f} ms | "
              f"event-to-enriched p95 {p95e/1000:.1f} s", flush=True)

    def run(self, idle_exit: float, block_ms: int = 1000) -> int:
        last = time.time()
        while True:
            resp = self.r.xreadgroup(GROUP, "worker-1", {STREAM: ">"},
                                     count=self.batch, block=block_ms)
            if not resp:
                if idle_exit and time.time() - last > idle_exit:
                    break
                continue
            last = time.time()
            for _stream, entries in resp:
                for msg_id, fields in entries:
                    rec = json.loads(fields["rec"])
                    ts = rec.get("ts_epoch_ms")
                    if ts:
                        st, eps = self.tracker.update(rec["agent"], ts)
                        rec["vsct_stratum"] = st
                        rec["vsct_eps"] = round(eps, 3)
                    else:
                        rec["vsct_stratum"] = None
                        rec["vsct_eps"] = None
                    self.n_in += 1
                    self._emit(self.builder.ingest(rec))
                    self.r.xack(STREAM, GROUP, msg_id)
        # end of stream: close all open 60 s buckets
        self._emit(self.builder.flush())
        self._summary()
        return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--artifacts", required=True)
    ap.add_argument("--redis-url", default="redis://127.0.0.1:6379/0")
    ap.add_argument("--writeback", action="store_true",
                    help="write enriched docs to the Wazuh indexer")
    ap.add_argument("--out", help="also write enriched docs to this ndjson")
    ap.add_argument("--batch", type=int, default=200)
    ap.add_argument("--idle-exit", type=float, default=0.0,
                    help="exit after N seconds without new messages (0 = run)")
    args = ap.parse_args()

    svc = Service(args.artifacts, args.redis_url, args.writeback, args.out,
                  args.batch)

    def _stop(_sig, _frm):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, _stop)
    try:
        return svc.run(args.idle_exit)
    except KeyboardInterrupt:
        svc._emit(svc.builder.flush())
        svc._summary()
        print("stopped (flushed open buckets)", flush=True)
        return 0


if __name__ == "__main__":
    sys.exit(main())
