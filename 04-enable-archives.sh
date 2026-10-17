#!/usr/bin/env bash
# VSCT Lab — enable the Wazuh raw-archive event stream and verify shipping.
# Idempotent; safe to re-run. Called automatically at the end of 01-wazuh-single-node.sh.
#
# WHY THIS EXISTS (do not "simplify" by bind-mounting a custom filebeat.yml):
#   The wazuh-manager image's startup script edits /etc/filebeat/filebeat.yml in
#   place with `sed -i` (rename). Renaming over a bind-mount point fails with EBUSY,
#   so the SSL/credential placeholder lines never get filled; filebeat then fails
#   TLS against the indexer ("x509: certificate signed by unknown authority") and
#   NOTHING is shipped (no alerts, no archives). Enabling archives from *inside*
#   the container (below) edits the container's own copy — the supported path.
#
#   Also: do NOT try `s6-svc -r .../filebeat` to reload filebeat — the image ships
#   a `finish` hook that tears the whole service tree down when filebeat exits.
#   We restart the manager container explicitly instead.
set -euo pipefail

C=single-node-wazuh.manager-1

if ! docker info >/dev/null 2>&1; then
  echo "docker is not accessible for this user. Run:  sg docker -c 'bash 04-enable-archives.sh'"
  exit 1
fi

echo "== [1/3] enabling archives fileset (precise, only the 6-space 'enabled: false' line) ..."
docker exec "$C" sed -i 's/^      enabled: false/      enabled: true/' /etc/filebeat/filebeat.yml
docker exec "$C" grep -n -A2 'archives:' /etc/filebeat/filebeat.yml

echo "== [2/3] restarting manager container so filebeat picks the config up ..."
docker restart "$C" >/dev/null
sleep 45

echo "== [3/3] verifying pipeline ..."
docker exec "$C" /usr/share/filebeat/bin/filebeat test output -c /etc/filebeat/filebeat.yml | tail -4

line=""
for _ in 1 2 3 4 5 6 7 8; do
  line=$(docker logs --since 3m "$C" 2>&1 | grep 'Enabled modules/filesets' | tail -1 || true)
  case "$line" in *archives*) break ;; esac
  sleep 5
done
echo "-- filesets: ${line:-<none seen>}"
case "$line" in
  *archives*) ;;
  *) echo "WARNING: archives fileset not confirmed in filebeat startup logs"; exit 1 ;;
esac

echo "OK — archives stream active (wazuh-archives-4.x-* indices appear in the indexer)."
