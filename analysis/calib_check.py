"""A6 calibration-slice checker — benign calibration points per volume stratum.

Answers the freeze question (remaining-work.md, A6 checklist): does the chosen
``--calib-rule`` give every stratum >= N_min (default 40) benign calibration
events on the actual corpus? It also prints the exact session list the rule
selects, so that list can be frozen and the test-week runs pinned with
``--calib-rule ids:<...>``.

Why pin with ids: ``select_splits`` reserves the calibration slice from ALL
included sessions. Re-applying ``last-per-cell`` to the grown weeks 1-3
corpus at test time would pick the newest session per cell -- which, once the
test week populates the same cells, pulls test-week sessions into calibration
(leakage) and shortens the test stream. The frozen invocation is therefore
``--calib-rule ids:<frozen list>`` (recipe: docs/run-recipe.md).

Reads Step-2 outputs only (dataset days + the session inclusion rule).

    ~/.venvs/vsct-analysis/bin/python analysis/calib_check.py \
        --calib-rule last-per-cell                    # at the A5 window
    ~/.venvs/vsct-analysis/bin/python analysis/calib_check.py \
        --calib-rule ids:<frozen> --test-rule ids:<15 test ids>

Exit code 0 = every stratum >= N_min; 1 = a stratum is short (accepted only
with a documented pooled-shrinkage rationale in the freeze record).
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
sys.path.insert(0, HERE)

import baseline as B  # noqa: E402  split rules / strata / N_min
import dataset as D  # noqa: E402  inclusion rule (official & QC & !rehearsal)


def dataset_days(arg: str | None) -> list[str]:
    if arg:
        return [d.strip() for d in arg.split(",") if d.strip()]
    days = []
    for f in sorted(os.listdir(OUT)):
        if f.startswith("dataset-") and f.endswith(".ndjson.gz"):
            days.append(f[len("dataset-"):-len(".ndjson.gz")])
    return days


def benign_points(days: list[str]) -> dict:
    """(session_id, stratum) -> benign events inside included sessions."""
    counts: dict[tuple, int] = {}
    for day in days:
        path = os.path.join(OUT, f"dataset-{day}.ndjson.gz")
        with gzip.open(path, "rt") as f:
            for line in f:
                r = json.loads(line)
                if r.get("status") != "benign":
                    continue
                sid = r.get("session_id")
                if sid is None:
                    continue
                key = (sid, r.get("stratum"))
                counts[key] = counts.get(key, 0) + 1
    return counts


def split_counts(sessions: list[dict], counts: dict) -> tuple[dict, int]:
    per = {s: 0 for s in B.STRATA}
    other = 0
    sids = {x["session_id"] for x in sessions}
    for (sid, s), v in counts.items():
        if sid not in sids:
            continue
        if s in per:
            per[s] += v
        else:
            other += v
    return per, other


def show(name: str, sessions: list[dict], per: dict, other: int) -> None:
    line = ", ".join(f"{s}={per[s]}" for s in B.STRATA)
    if other:
        line += f", other={other}"
    print(f"{name:5s}  : {len(sessions)} session(s) | benign points: {line}")


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--calib-rule", default="last-per-cell")
    ap.add_argument("--test-rule", default="none")
    ap.add_argument("--days", help="comma list (default: all dataset days)")
    ap.add_argument("--n-min", type=int, help="override N_min (default: harness)")
    ap.add_argument("--linux-only", action="store_true",
                    help="restrict included sessions to Linux endpoints "
                         "(final 26-Oct proposal §1.6/§3.2)")
    args = ap.parse_args()
    n_min = args.n_min if args.n_min is not None else B.N_MIN

    _by_id, included, _excluded = D.load_sessions()
    if not included:
        sys.exit("no included sessions (labels/collections.jsonl)")
    n_all = len(included)
    included = B.filter_sessions(included, args.linux_only)
    if args.linux_only:
        print(f"scope  : linux-only -- {len(included)}/{n_all} included "
              f"session(s); Windows sessions excluded")
    if not included:
        sys.exit("no included Linux sessions after --linux-only filter")
    splits = B.select_splits(included, args.calib_rule, args.test_rule)
    days = dataset_days(args.days)
    counts = benign_points(days)

    print(f"corpus : {len(days)} dataset day(s): {', '.join(days)}")
    print(f"labels : {len(included)} included session(s)")
    print(f"rule   : calib={args.calib_rule!r} test={args.test_rule!r} "
          f"n_min={n_min}")
    fb = splits["_info"]["calib"].get("fallback")
    if fb:
        print(f"note   : calib rule fallback -- {fb}")

    calib_per, calib_other = split_counts(splits["calib"], counts)
    show("calib", splits["calib"], calib_per, calib_other)
    if splits["test"]:
        test_per, test_other = split_counts(splits["test"], counts)
        show("test ", splits["test"], test_per, test_other)
    train_per, train_other = split_counts(splits["train"], counts)
    show("train", splits["train"], train_per, train_other)

    short = [s for s in B.STRATA if calib_per[s] < n_min]
    print("verdict: " + ("PASS" if not short else "FAIL")
          + " -- calib benign points "
          + ", ".join(f"{s}={calib_per[s]}" for s in B.STRATA))
    if short:
        print(f"short strata (< {n_min}): {', '.join(short)} -- accept only "
              f"with a documented pooled-shrinkage rationale in the freeze "
              f"record")

    if splits["calib"]:
        print("calib sessions (freeze this list):")
        for x in splits["calib"]:
            print(f"  {x['session_id']}  regime={x.get('regime')}  "
                  f"technique={x.get('technique')}  agent={x.get('agent')}")
        ids = ",".join(x["session_id"] for x in splits["calib"])
        print(f"freeze string: --calib-rule ids:{ids}")
    if splits["test"]:
        ids = ",".join(x["session_id"] for x in splits["test"])
        print(f"test pin     : --test-rule ids:{ids}")
    return 1 if short else 0


if __name__ == "__main__":
    sys.exit(main())
