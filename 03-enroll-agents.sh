#!/usr/bin/env bash
# VSCT Lab — install and enroll Wazuh agents on the Linux endpoints (lab1, lab2).
# Prereqs: Wazuh manager containers healthy; VMs reachable; SSH aliases configured.
# Usage: bash 03-enroll-agents.sh
set -euo pipefail

MANAGER=192.168.122.1
SSH="ssh -i $HOME/.ssh/id_ed25519 -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null"

enroll() {
  local host=$1
  echo "--- $host"
  $SSH "$host" 'bash -s' <<EOS
set -euo pipefail

if [ ! -f /etc/apt/sources.list.d/wazuh.list ]; then
  curl -s https://packages.wazuh.com/key/GPG-KEY-WAZUH | sudo gpg --no-default-keyring --keyring gnupg-ring:/usr/share/keyrings/wazuh.gpg --import
  sudo chmod 644 /usr/share/keyrings/wazuh.gpg
  echo "deb [signed-by=/usr/share/keyrings/wazuh.gpg] https://packages.wazuh.com/4.x/apt/ stable main" | sudo tee /etc/apt/sources.list.d/wazuh.list >/dev/null
fi

sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq wazuh-agent

# point the agent at the manager over TCP (docker publishes 1514/tcp only)
sudo sed -i "s|<address>.*</address>|<address>$MANAGER</address>|" /var/ossec/etc/ossec.conf
sudo sed -i "s|<protocol>udp</protocol>|<protocol>tcp</protocol>|" /var/ossec/etc/ossec.conf

# enroll (authd has no password requirement in this lab)
sudo /var/ossec/bin/agent-auth -m $MANAGER || true
sudo systemctl enable --now wazuh-agent
sudo systemctl restart wazuh-agent
sleep 4
echo -n "agent state: "; sudo systemctl is-active wazuh-agent
sudo grep -E "Connected|Valid key" /var/ossec/logs/ossec.log | tail -2 || true
EOS
}

enroll lab1
enroll lab2

echo
echo "Enrolled. Verify on the manager:  sg docker -c 'docker exec -it \$(sg docker -c \"docker ps -qf name=wazuh.manager\") /var/ossec/bin/agent_control -l'"
