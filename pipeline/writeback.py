#!/usr/bin/env python3
"""Indexer write-back for enriched VSCT alerts (F2).

The live path never modifies the Wazuh manager container: enriched documents
are written to a *separate* index (``vsct-enriched-YYYY.MM.DD``) through the
same indexer API the dashboard reads.  This is additive, replay-safe
(idempotent by original ``doc_id``) and cannot disturb collection.

Dependency-free (stdlib urllib) so the service can run without extra wheels.
"""
from __future__ import annotations

import base64
import json
import ssl
import time
import urllib.request

DEFAULT_URL = "https://localhost:9200"
DEFAULT_AUTH = "admin:SecretPassword"  # lab-only credential (compose/.env)


class IndexerWriter:
    def __init__(self, url: str = DEFAULT_URL, auth: str = DEFAULT_AUTH,
                 prefix: str = "vsct-enriched", timeout: int = 60) -> None:
        self.url = url.rstrip("/")
        self.auth = base64.b64encode(auth.encode()).decode()
        self.prefix = prefix
        self.timeout = timeout
        self.ctx = ssl._create_unverified_context()

    def _date_index(self, doc: dict) -> str:
        ts = doc.get("ts_epoch_ms")
        if ts:
            day = time.strftime("%Y.%m.%d", time.gmtime(ts / 1000.0))
        else:
            day = time.strftime("%Y.%m.%d", time.gmtime())
        return f"{self.prefix}-{day}"

    def bulk(self, docs: list[dict], refresh: bool = False) -> dict:
        if not docs:
            return {"took": 0, "errors": False, "items": []}
        lines = []
        for d in docs:
            lines.append(json.dumps(
                {"index": {"_index": self._date_index(d), "_id": d["doc_id"]}}))
            lines.append(json.dumps(d, sort_keys=True))
        body = ("\n".join(lines) + "\n").encode()
        req = urllib.request.Request(
            f"{self.url}/_bulk?refresh={'true' if refresh else 'false'}",
            data=body, method="POST",
            headers={"Content-Type": "application/x-ndjson",
                     "Authorization": f"Basic {self.auth}"})
        with urllib.request.urlopen(req, context=self.ctx,
                                    timeout=self.timeout) as r:
            return json.loads(r.read())

    def count(self, index: str) -> int:
        req = urllib.request.Request(
            f"{self.url}/{index}/_count",
            headers={"Authorization": f"Basic {self.auth}"})
        with urllib.request.urlopen(req, context=self.ctx,
                                    timeout=self.timeout) as r:
            return int(json.loads(r.read())["count"])
