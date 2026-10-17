#!/usr/bin/env bash
# VSCT Lab — provision a Linux endpoint for the M3 attack playbooks (idempotent).
# Run ON the endpoint with sudo:   sudo bash provision-target-linux.sh
#
# Plants (in this controlled lab only):
#   1. labuser        — low-priv account with a NOPASSWD sudoers misconfiguration
#   2. svc-backup     — "service account" standing in for leaked credentials
#   3. backup-helper  — deliberately vulnerable SUID-root helper (T1068 story)
#   4. /srv/finance/payroll.csv — root-only bait (proof of privilege)
#   5. sshd: password auth for the lab accounts; auditd: execve capture (vsct_exec)
set -euo pipefail

[ "$(id -u)" -eq 0 ] || { echo "run with sudo" >&2; exit 1; }

echo "== VSCT target provisioning on $(hostname) $(date -u +%Y-%m-%dT%H:%M:%SZ)"

# --- 1. accounts --------------------------------------------------------------
if ! id labuser >/dev/null 2>&1; then
  useradd -m -s /bin/bash labuser
fi
echo 'labuser:lab-pw-1' | chpasswd

if ! id svc-backup >/dev/null 2>&1; then
  useradd -m -s /bin/bash svc-backup
fi
echo 'svc-backup:lab-pw-2' | chpasswd

# --- 2. planted sudoers misconfiguration (T1548.003 story) --------------------
cat >/etc/sudoers.d/90-lab-misconfig <<'EOF'
# VSCT lab — planted misconfiguration: NOPASSWD on a GTFOBins-classic binary.
labuser ALL=(root) NOPASSWD: /usr/bin/find
EOF
chmod 440 /etc/sudoers.d/90-lab-misconfig
visudo -c >/dev/null

# --- 3. planted vulnerable SUID binary (T1068 story) ---------------------------
if [ ! -x /usr/local/bin/backup-helper ]; then
  if ! command -v cc >/dev/null && ! command -v gcc >/dev/null; then
    apt-get update -qq
    DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends gcc libc6-dev
  fi
  cat >/usr/local/src/backup-helper.c <<'EOF'
/* VSCT lab — deliberately vulnerable SUID helper. Authored for this lab only.
 * Simulates a classic misconfigured workflow: a world-writable config file
 * decides what the root-owned SUID binary executes. */
#include <grp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(void)
{
    if (geteuid() == 0) {          /* normalise to full root before the exec */
        setgid(0);
        setgroups(0, NULL);
        setuid(0);
    }

    FILE *f = fopen("/tmp/backup.conf", "r");
    if (!f) { fputs("backup-helper: cannot read /tmp/backup.conf\n", stderr); return 1; }

    char line[512], tool[512] = "";
    while (fgets(line, sizeof line, f)) {
        if (strncmp(line, "BACKUP_TOOL=", 12) == 0) {
            strncpy(tool, line + 12, sizeof tool - 1);
            tool[strcspn(tool, "\r\n")] = '\0';
        }
    }
    fclose(f);
    if (!tool[0]) { fputs("backup-helper: BACKUP_TOOL not set\n", stderr); return 2; }

    char cmd[1024];
    snprintf(cmd, sizeof cmd, "%s --dry-run", tool);
    return system(cmd);
}
EOF
  cc -O0 -Wall -o /usr/local/bin/backup-helper /usr/local/src/backup-helper.c
  chown root:root /usr/local/bin/backup-helper
  chmod 4755 /usr/local/bin/backup-helper
fi

# world-writable config the helper trusts (the planted flaw); reset to benign
echo 'BACKUP_TOOL=/usr/bin/rsync' >/tmp/backup.conf
chown root:root /tmp/backup.conf
chmod 666 /tmp/backup.conf

# --- 4. bait data (the "proof of privilege") ----------------------------------
mkdir -p /srv/finance
cat >/srv/finance/payroll.csv <<'EOF'
employee,role,monthly_etb
Zekarias Nigusu,researcher,0
labuser,tester,1
EOF
chown root:root /srv/finance/payroll.csv
chmod 600 /srv/finance/payroll.csv

# --- 5. sshd: password auth for the lab accounts ------------------------------
# NB: sshd uses the FIRST value seen. Cloud images set PasswordAuthentication no
# in 60-cloudimg-settings.conf, so our file must sort before it.
rm -f /etc/ssh/sshd_config.d/99-vsct-lab.conf
cat >/etc/ssh/sshd_config.d/00-vsct-lab.conf <<'EOF'
# VSCT lab — password auth for the simulated compromised accounts.
PasswordAuthentication yes
EOF
systemctl reload ssh 2>/dev/null || systemctl restart ssh 2>/dev/null || true

# --- 6. auditd: targeted asset watches for the M3 analysis --------------------
# A SOC watches privileged artifacts and sensitive data, not every execve:
# blanket (auid-filtered) execve auditing inflated benign archive volume ~14x
# at the low regime in our measurement (benign/README.md, telemetry-policy
# experiment), so the lab policy is targeted watches — records fire only when
# the attack touches these objects.
rm -f /etc/audit/rules.d/40-vsct-execve.rules
cat >/etc/audit/rules.d/40-vsct-audit.rules <<'EOF'
# VSCT lab — targeted audit watches (one key per object)
# privileged helper binary: log every execution
-a always,exit -F arch=b64 -S execve -F path=/usr/local/bin/backup-helper -k vsct_suid
# sensitive data and the helper's config: log access
-w /srv/finance/payroll.csv -p rwa -k vsct_finance
-w /tmp/backup.conf -p wa -k vsct_conf
EOF
chmod 640 /etc/audit/rules.d/40-vsct-audit.rules
# Removing a rules FILE does not unload older runtime revisions — flush first,
# then load the current file set (blanket-rule deployments learned this the hard way).
auditctl -D >/dev/null 2>&1 || true
augenrules --load >/dev/null 2>&1 || true
sleep 1
if auditctl -l 2>/dev/null | grep -q vsct_suid; then
  echo "audit: targeted vsct_* rules loaded"
else
  echo "audit: WARNING — vsct_* rules not visible in auditctl -l"
fi
if auditctl -l 2>/dev/null | grep -q 'auid>=1000'; then
  echo "audit: WARNING — old blanket auid rule still loaded!"
fi

date -u +%Y-%m-%dT%H:%M:%SZ >/etc/vsct-provisioned-at
echo "== provisioned state:"
id labuser
id svc-backup
ls -l /usr/local/bin/backup-helper /tmp/backup.conf /srv/finance/payroll.csv
grep -h . /etc/sudoers.d/90-lab-misconfig
