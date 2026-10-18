# Lab overrides for the upstream wazuh-docker stack

The Wazuh stack is the upstream [wazuh/wazuh-docker](https://github.com/wazuh/wazuh-docker)
checkout — cloned fresh at the latest `v4.*` tag by `01-wazuh-single-node.sh`
(v4.14.9 as of 2026-10-17). The clone lives at `compose/wazuh-docker/` and is
deliberately **not** tracked in git.

## `wazuh_manager.conf`

Copy of `single-node/config/wazuh_cluster/wazuh_manager.conf` after the lab's edit.
The single change vs upstream is:

```xml
<logall_json>yes</logall_json>   <!-- upstream: no -->
```

which turns on the full JSON archive stream (`wazuh-archives-*`) that the daily
`pull-archives.py` export depends on. To restore:

```bash
cp compose/lab-overrides/wazuh_manager.conf \
   compose/wazuh-docker/single-node/config/wazuh_cluster/wazuh_manager.conf
# then recreate the manager so the bind-mount re-resolves:
#   cd compose/wazuh-docker/single-node && docker compose up -d --force-recreate wazuh.manager
```

Archives are additionally enabled from *inside* the container by `04-enable-archives.sh`
(see the repo README for the why).
