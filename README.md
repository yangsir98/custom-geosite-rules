# DataWave HK custom geosite rules

This repository builds Xray-compatible geosite DAT data.

Sources:
- https://github.com/v2fly/domain-list-community
- Reviewed custom category files in `custom-data/`

Build output on the `rules` branch:
- `custom-geosite.dat`
- `custom-geosite.dat.sha256sum`
- `custom-tw-ai.txt`, `custom-tw-crypto.txt`, `custom-tw-local.txt`,
  `custom-tw-media.txt`, `custom-tw-shortvideo.txt`, `custom-tw-all.txt`

The workflow pulls upstream domain-list-community daily, merges the custom categories, builds the DAT on GitHub-hosted runners, and publishes the result to the `rules` branch.

Do not store server configurations, UUIDs, REALITY private keys, SSH keys, API tokens, or other secrets in this repository.

## naiveproxy / Caddy 消费契约

- `custom-data/` 下的五个 `custom-tw-*` 分类（`custom-tw-ai`、
  `custom-tw-crypto`、`custom-tw-local`、`custom-tw-media`、
  `custom-tw-shortvideo`）是源格式，包含 `include:`，每日 CI 递归展开
  v2fly/domain-list-community 上游后，在 `rules` 分支发布同名 `.txt`
  扁平清单，另有五分类并集 `custom-tw-all.txt`。
- 扁平清单面向 Caddy host 匹配器：每行一个域名，全部小写、去重、
  字典序排序，无注释、无时间戳；仅包含精确域名与 `*.` 前缀通配，
  不含 regexp/keyword。裸域名与 `domain:` 条目展开为域名本身加
  `*.域名`、`*.*.域名`、`*.*.*.域名` 四行（Caddy host 通配只匹配
  一级标签，`ios.chat.openai.com` 这类深层主机需要多级通配行），
  `full:` 条目只输出域名本身一行，`@` 属性在展开时剥离。
- 源文件中不得出现 `regexp:` 与 `keyword:` 条目；确需模糊匹配时，用
  最近的可用 `domain:`/`full:` 近似替代并在注释中说明。上游展开中出现
  未映射的 regexp/keyword 时 CI 直接失败，不会静默产出残缺清单。
- `custom-geosite.dat` 面向 mihomo/xray 的 geosite 消费，与 `.txt`
  扁平清单两套产物并存、互不影响，发布在同一 `rules` 分支。
