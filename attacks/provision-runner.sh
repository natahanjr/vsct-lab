#!/usr/bin/env bash
# VSCT Lab — provision the attack-runner (idempotent). Run ON attack-runner:
#   bash provision-runner.sh
set -euo pipefail

if ! command -v sshpass >/dev/null 2>&1; then
  sudo -n apt-get update -qq
  sudo -n DEBIAN_FRONTEND=noninteractive apt-get install -y -qq sshpass
fi

mkdir -p "$HOME/attacks/labels/exec-logs"

cat > "$HOME/attacks/targets.env" <<'EOF'
# VSCT lab attack inventory (host-only network 192.168.122.0/24)
EP1=192.168.122.11
EP2=192.168.122.12
WIN1=192.168.122.31
LABUSER_PW=lab-pw-1
SVCBACKUP_PW=lab-pw-2
LABADMIN_PW=LabAdmin#2026
EOF

for ip in 192.168.122.11 192.168.122.12; do
  if ping -c1 -W1 "$ip" >/dev/null 2>&1; then echo "$ip reachable"; else echo "$ip NOT reachable"; fi
done

echo "runner provisioned: $(hostname) $(date -u +%Y-%m-%dT%H:%M:%SZ)"
