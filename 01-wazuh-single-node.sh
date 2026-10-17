#!/usr/bin/env bash
# VSCT Lab — deploy Wazuh (manager + indexer + dashboard) via official docker stack
# Usage:  bash 01-wazuh-single-node.sh        (after 00-install-prereqs.sh + re-login)
set -euo pipefail

BASE="$(cd "$(dirname "$0")" && pwd)"
cd "$BASE/compose"

if ! docker info >/dev/null 2>&1; then
  echo "ERROR: docker is not accessible for the current user."
  echo "Log out and back in (needed after 00-install-prereqs.sh), or run:"
  echo "  sg docker -c 'bash 01-wazuh-single-node.sh'"
  exit 1
fi

TAG=$(git ls-remote --tags --refs https://github.com/wazuh/wazuh-docker.git | awk -F/ '{print $NF}' | grep -E '^v4\.' | sort -V | tail -1)
TAG="${TAG:-v4.14.9}"
echo "Using wazuh-docker tag: $TAG"

if [ ! -d wazuh-docker ]; then
  git clone --depth 1 -b "$TAG" https://github.com/wazuh/wazuh-docker.git
else
  echo "compose/wazuh-docker already exists — reusing."
fi

cd wazuh-docker/single-node

if [ ! -f config/wazuh_indexer_ssl_certs/root-ca.pem ]; then
  echo "Generating indexer certificates ..."
  docker compose -f generate-indexer-certs.yml run --rm generator
else
  echo "Certificates already present — skipping generation."
fi

echo "Starting stack (first run pulls ~3-4 GB of images; be patient) ..."
docker compose up -d

echo "Waiting 45 s for services ..."
sleep 45
docker compose ps

echo
echo "=== Credentials (from docker-compose.yml) ==="
grep -E 'PASSWORD' docker-compose.yml || true
echo
echo "Dashboard:  https://localhost   (accept the self-signed cert warning)"
echo "API:        https://localhost:55000"
echo
echo "Enabling archives stream + verifying the filebeat -> indexer pipeline ..."
bash "$BASE/04-enable-archives.sh"
