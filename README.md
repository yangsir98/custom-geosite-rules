# DataWave HK custom geosite rules

This repository builds Xray-compatible geosite DAT data.

Sources:
- https://github.com/v2fly/domain-list-community
- Reviewed custom category files in `custom-data/`

Build output on the `rules` branch:
- `custom-geosite.dat`
- `custom-geosite.dat.sha256sum`

The workflow pulls upstream domain-list-community daily, merges the custom categories, builds the DAT on GitHub-hosted runners, and publishes the result to the `rules` branch.

Do not store server configurations, UUIDs, REALITY private keys, SSH keys, API tokens, or other secrets in this repository.
