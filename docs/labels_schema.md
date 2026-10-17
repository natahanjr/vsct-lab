# Ground-truth label schema

File: `labels/executions.jsonl` — one JSON object per line, one line per malicious execution.
Written by the orchestrator at execution time (never hand-edited after the collection day closes).

| Field | Type | Notes |
|-------|------|-------|
| `exec_id` | string | e.g. `20261110T143012-t1548003-ep1-r2` |
| `technique` | string | ATT&CK ID: `T1548.003`, `T1548.002`, `T1068`, `T1078` |
| `tactic` | string | `privilege-escalation` |
| `host` | string | `ubuntu-ep-1` \| `ubuntu-ep-2` \| `win-ep-1` |
| `user` | string | account used for the execution |
| `start_utc` | string | ISO-8601 UTC, NTP-synced clock |
| `end_utc` | string | ISO-8601 UTC |
| `regime` | string | benign volume regime active at start: `quiet` \| `low` \| `medium` \| `high` |
| `params` | object | command variant, path, payload reference |
| `expected_observables` | array | process names / event types reviewers should find in Wazuh |
| `capture_verified` | bool | set true only after the execution is found in the Wazuh archive |

## Correction policy

- Labels are frozen once the collection day is archived.
- Any correction is appended to `labels/fixups.jsonl`:
  `{"exec_id": ..., "field": ..., "old": ..., "new": ..., "reason": ..., "utc": ...}`
- Pipeline code applies fixups at load time — raw label files stay untouched.
