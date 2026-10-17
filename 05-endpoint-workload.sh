#!/usr/bin/env bash
# VSCT Lab — endpoint workload setup (run ON an endpoint VM with sudo).
#   * installs nginx (source of HTTP access-log events)
#   * teaches the Wazuh agent to read /var/log/nginx/access.log
#   * verifies locally
# Idempotent; safe to re-run.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "run with sudo:  sudo bash 05-endpoint-workload.sh"
  exit 1
fi

if ! command -v nginx >/dev/null 2>&1; then
  echo "-- installing nginx ..."
  DEBIAN_FRONTEND=noninteractive apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq nginx
else
  echo "-- nginx already installed"
fi
systemctl enable nginx >/dev/null 2>&1 || true
systemctl restart nginx

CONF=/var/ossec/etc/ossec.conf
if grep -q '/var/log/nginx/access.log' "$CONF"; then
  echo "-- nginx access log already monitored by the Wazuh agent"
else
  echo "-- adding /var/log/nginx/access.log to the Wazuh agent config ..."
  cp "$CONF" "$CONF.bak-$(date +%s)"
  python3 - "$CONF" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
block = """  <localfile>
    <log_format>syslog</log_format>
    <location>/var/log/nginx/access.log</location>
  </localfile>

"""
i = s.rfind("</ossec_config>")
if i == -1:
    raise SystemExit("no </ossec_config> found")
open(p, "w").write(s[:i] + block + s[i:])
PY
  systemctl restart wazuh-agent
fi

sleep 2
echo "-- status:  nginx=$(systemctl is-active nginx)  wazuh-agent=$(systemctl is-active wazuh-agent)"
for _ in 1 2 3; do curl -s -o /dev/null http://127.0.0.1/ || true; done
echo "-- local check: $(curl -s -o /dev/null -w 'HTTP %{http_code}' http://127.0.0.1/)"
echo "-- last nginx access log line:"
tail -1 /var/log/nginx/access.log || true
