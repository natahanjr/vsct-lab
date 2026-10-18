# vsct-lab

Controlled SOC testbed for the VSCT thesis experiments (Wazuh false negatives →
volume-adaptive ML framework for stealthy privilege escalation).

> **Status (2026-10-18).** Pre-registration v1.0 approved & frozen
> (`docs/pre-registration.md`; hash in `docs/pre-registration.sha256`). Official
> collection underway — nightly batches; live log in `collection/CHANGELOG.md`,
> schedule & milestones in `PLAN.md`. Private repo until results are published.

Not tracked in git: `data/raw/` (immutable daily archive pulls — released
separately), `images/*.img` and `isos/*.iso` (downloadable media), and the
vendored `compose/wazuh-docker/` clone (fetched by `01-wazuh-single-node.sh`;
the lab's config override is preserved in `compose/lab-overrides/`).

## Quickstart (in order)

1. `sudo bash 00-install-prereqs.sh` — one-time; asks your password, then **log out & back in**.
2. `bash 01-wazuh-single-node.sh` — deploys Wazuh v4.14.x single-node via Docker
   (first run pulls ~3–4 GB of images). Ends by enabling the archives stream and
   verifying the filebeat → indexer pipeline (`04-enable-archives.sh`).
3. `02-*.sh` — VM creation scripts, added after step 1 succeeds.

Full schedule and milestones: see `PLAN.md`.

## Notes / gotchas (learned the hard way)

- **Never bind-mount a custom `filebeat.yml` into the manager container.** The image's
  startup script edits `/etc/filebeat/filebeat.yml` in place with `sed -i`; renaming over
  a bind-mount point fails, the SSL/credential lines never get filled, and filebeat then
  fails TLS to the indexer ("certificate signed by unknown authority") — nothing ships.
  Archives are enabled from *inside* the container by `04-enable-archives.sh`.
- After changing any bind-mounted config of a **running** container, recreate that service
  (`docker compose up -d --force-recreate <service>`) so the bind re-resolves to the file.
- Raw event stream: `/var/ossec/logs/archives/archives.json` inside the manager container,
  shipped to indexer indices `wazuh-archives-4.x-YYYY.MM.DD`.
- **Frozen daily raw logs**: `pull-archives.py` exports one day of
  `wazuh-archives-4.x-*` to `data/raw/YYYY-MM-DD/archives.ndjson.gz` + manifest
  (sha256). Run it for every day that produced measurement data.
- **Windows endpoint (win-ep-1) is the fragile one** — after *every* reboot run the
  health check in `vms/win-ep-1-runbook.md`: labadmin autologon session `Active`,
  sshd Running (the OpenSSH capability finalization can delete the service —
  documented repair), WazuhSvc Running, Defender engines False (a boot keepalive
  re-applies them), network profile Private.

## Folders

| Folder | Purpose |
|--------|---------|
| `attacks/` | attack playbooks + orchestrator (W3) |
| `benign/` | benign traffic generators & volume controller (W2) |
| `labels/` | ground-truth execution logs (JSONL) |
| `data/` | raw log archives, per day |
| `pipeline/` | parsers, features, models (C1 baseline, VSCT) |
| `vms/` | cloud-init configs for endpoints |
| `compose/` | Wazuh Docker stack |
| `docs/` | plan, schemas, pre-registration |
| `images/` | base cloud images |
