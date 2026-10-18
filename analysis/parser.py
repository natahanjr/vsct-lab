#!/usr/bin/env python3
"""VSCT analysis — Step 1: canonical archive parser.

Reads frozen raw archives (`data/raw/<day>/archives.ndjson.gz`, Elasticsearch
export format `{"_id": ..., "doc": {...}}` for Wazuh `wazuh-archives-*`) and
emits one *canonical event record* per **lab-endpoint** document.

Policies (see docs/analysis-schema.md for the full contract):
  * endpoints only   — agent.name in {ubuntu-ep-1, ubuntu-ep-2, win-ep-1};
                       manager/internal docs are counted and dropped;
  * dedupe           — by export `_id`, first occurrence wins;
  * order            — input order preserved (archives are export-ordered);
  * stdlib only      — no third-party dependencies;
  * deterministic    — gzip mtime=0, sorted JSON keys, stable formatting;
                       re-running on the same input yields identical bytes.

Usage:
  python3 analysis/parser.py                    # all days in data/raw/
  python3 analysis/parser.py --day 2026-10-18   # one day
  python3 analysis/parser.py --input F --output G   # explicit files
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, "data", "raw")
OUT = os.path.join(HERE, "out")

ENDPOINTS = {"ubuntu-ep-1", "ubuntu-ep-2", "win-ep-1"}
PARSER_VERSION = "step1-v1"

_AUDIT_EPOCH = re.compile(r"audit\((\d+\.\d+):")
_WIN_TIME = re.compile(
    r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?)\d*Z$"
)
_TS_FMT = "%Y-%m-%dT%H:%M:%S.%fZ"


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _iso_utc(epoch_s: float) -> str:
    dt = datetime.fromtimestamp(epoch_s, tz=timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _parse_at_ts(raw: str | None) -> int | None:
    """Parse '@timestamp' to epoch ms; None when unparsable/absent."""
    if not raw:
        return None
    try:
        dt = datetime.strptime(raw, _TS_FMT)
        return int(dt.replace(tzinfo=timezone.utc).timestamp() * 1000)
    except ValueError:
        return None


def _parse_ts_src(doc: dict, full_log: str) -> str | None:
    """Best-effort source-event time (not the primary key).

    Windows: `data.win.system.systemTime` (100-ns precision; truncated to us).
    Linux audit: epoch embedded in `full_log` (`msg=audit(<epoch>:<id>)`).
    """
    data = doc.get("data") or {}
    win = data.get("win")
    if isinstance(win, dict):
        sysd = win.get("system")
        if isinstance(sysd, dict):
            st = sysd.get("systemTime")
            if isinstance(st, str):
                m = _WIN_TIME.match(st)
                if m:
                    return m.group(1) + "Z"
    m = _AUDIT_EPOCH.search(full_log or "")
    if m:
        try:
            return _iso_utc(float(m.group(1)))
        except (ValueError, OverflowError, OSError):
            return None
    return None


def canonical_record(outer: dict) -> dict | None:
    """Map one export line to a canonical record (None if not an endpoint doc)."""
    doc = outer.get("doc")
    if not isinstance(doc, dict):
        return None
    agent = doc.get("agent") or {}
    name = agent.get("name")
    if name not in ENDPOINTS:
        return None

    rule = doc.get("rule") or {}
    decoder = doc.get("decoder") or {}
    ts_raw = doc.get("@timestamp")
    full_log = doc.get("full_log") or ""

    lvl = rule.get("level")
    try:
        rule_level = int(lvl) if lvl is not None else None
    except (TypeError, ValueError):
        rule_level = None

    return {
        "doc_id": outer.get("_id"),
        "ts": ts_raw if isinstance(ts_raw, str) else None,
        "ts_epoch_ms": _parse_at_ts(ts_raw if isinstance(ts_raw, str) else None),
        "ts_src": _parse_ts_src(doc, full_log),
        "agent": name,
        "agent_id": agent.get("id"),
        "platform": "linux" if str(name).startswith("ubuntu") else "windows",
        "decoder": decoder.get("name"),
        "location": doc.get("location"),
        "rule_id": str(rule["id"]) if rule.get("id") is not None else None,
        "rule_level": rule_level,
        "rule_groups": rule.get("groups") or None,
        "rule_description": rule.get("description"),
        "full_log": full_log,
        "data": doc.get("data") or None,
    }


def parse_file(in_path: str, out_path: str, day: str) -> dict:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    tmp_path = out_path + ".tmp"

    seen: set[str] = set()
    stats = {
        "day": day,
        "input_file": os.path.relpath(in_path, ROOT),
        "input_sha256": _sha256_file(in_path),
        "raw_lines": 0,
        "malformed_lines": 0,
        "duplicate_doc_ids": 0,
        "skipped_non_endpoint_total": 0,
        "skipped_by_agent": {},
        "kept": 0,
        "kept_by_agent": {},
        "kept_by_platform": {},
        "missing_timestamp": 0,
    }

    with open(tmp_path, "wb") as raw_out, gzip.GzipFile(
        fileobj=raw_out, mode="wb", compresslevel=6, mtime=0
    ) as gz:
        with gzip.open(in_path, "rt", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                stats["raw_lines"] += 1
                try:
                    outer = json.loads(line)
                except json.JSONDecodeError:
                    stats["malformed_lines"] += 1
                    continue
                obj_id = outer.get("_id")
                if obj_id in seen:
                    stats["duplicate_doc_ids"] += 1
                    continue
                seen.add(obj_id)
                rec = canonical_record(outer)
                if rec is None:
                    name = ((outer.get("doc") or {}).get("agent") or {}).get(
                        "name", "<none>"
                    )
                    stats["skipped_non_endpoint_total"] += 1
                    stats["skipped_by_agent"][name] = (
                        stats["skipped_by_agent"].get(name, 0) + 1
                    )
                    continue
                if rec["ts_epoch_ms"] is None:
                    stats["missing_timestamp"] += 1
                stats["kept"] += 1
                stats["kept_by_agent"][rec["agent"]] = (
                    stats["kept_by_agent"].get(rec["agent"], 0) + 1
                )
                stats["kept_by_platform"][rec["platform"]] = (
                    stats["kept_by_platform"].get(rec["platform"], 0) + 1
                )
                gz.write(
                    json.dumps(rec, sort_keys=True, separators=(",", ":")).encode()
                    + b"\n"
                )

    os.replace(tmp_path, out_path)

    accounted = (
        stats["malformed_lines"]
        + stats["duplicate_doc_ids"]
        + stats["skipped_non_endpoint_total"]
        + stats["kept"]
    )
    if accounted != stats["raw_lines"]:
        raise SystemExit(
            f"reconciliation failed: {accounted} accounted != "
            f"{stats['raw_lines']} raw lines"
        )

    stats["output_file"] = os.path.relpath(out_path, ROOT)
    stats["output_sha256"] = _sha256_file(out_path)
    stats["output_bytes"] = os.path.getsize(out_path)
    stats["parser_version"] = PARSER_VERSION
    with open(out_path.replace(".ndjson.gz", ".report.json"), "w") as f:
        json.dump(stats, f, indent=2, sort_keys=True)
        f.write("\n")
    return stats


def discover_days() -> list[str]:
    days = []
    for name in sorted(os.listdir(RAW)):
        p = os.path.join(RAW, name)
        if os.path.isdir(p) and os.path.exists(
            os.path.join(p, "archives.ndjson.gz")
        ):
            days.append(name)
    return days


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--day", help="single day YYYY-MM-DD under data/raw/")
    ap.add_argument("--input", help="explicit input file (use with --output)")
    ap.add_argument("--output", help="explicit output file (use with --input)")
    args = ap.parse_args()

    jobs: list[tuple[str, str, str]] = []
    if args.input:
        if not args.output:
            ap.error("--input requires --output")
        day = os.path.basename(os.path.dirname(args.input)) or "adhoc"
        jobs.append((args.input, args.output, day))
    elif args.day:
        jobs.append(
            (
                os.path.join(RAW, args.day, "archives.ndjson.gz"),
                os.path.join(OUT, f"events-{args.day}.ndjson.gz"),
                args.day,
            )
        )
    else:
        for day in discover_days():
            jobs.append(
                (
                    os.path.join(RAW, day, "archives.ndjson.gz"),
                    os.path.join(OUT, f"events-{day}.ndjson.gz"),
                    day,
                )
            )

    for in_path, out_path, day in jobs:
        if not os.path.exists(in_path):
            print(f"skip {day}: {in_path} not found", file=sys.stderr)
            continue
        st = parse_file(in_path, out_path, day)
        print(
            f"{day}: kept {st['kept']}/{st['raw_lines']} "
            f"(skipped {st['skipped_non_endpoint_total']} non-endpoint, "
            f"{st['duplicate_doc_ids']} dup, {st['malformed_lines']} malformed) "
            f"-> {st['output_file']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
