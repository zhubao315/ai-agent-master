# 本地实例升级 0.10.3 记录（2026-12-23）

实例：`dev-a-next`（192.168.1.3:8060，amd64，internal TLS，SQLite，4 容器）。
升级前：0.10.1.1（`ai-agent:20261220.1797744166-amd64`）+ ONLYOFFICE r17-fonts3，DB 026。
目标：**0.10.3**（`ai-agent:20261222.1797915072-amd64`，源码 37795f0d9）+ ONLYOFFICE **r19-fonts3**（`9.4.0-session.16-r19-fonts3-20261221.1797853735-amd64`）。
维护工具不变：Deploy 0.6.27 / Image 0.5.64 / Software 0.8.2。

## 1. 升级路径依据

官方 0.10.3 指南 §2：从 0.10.1（r17）跨版升级须先按 0.10.2 指南完成 **r17/r19 插件并存挂载**，再切主服务，主服务验收后再切 ONLYOFFICE 至 r19。DB 保持 `026_retire_image_inspection`，无需跨库 component.json。

## 2. 预检与备份

- 三份 SHA256 与交付 `.sha256` 逐位一致：0.10.3 主镜像 tar `70a598ef…`、component.json `567bd580…`、r19 Office tar `422a8e8a…`。
- `deploy status` healthy/idle/无 pending；DB `PRAGMA quick_check` ok、26 迁移；AllFonts 基线 `cc7c4bbf…`；`onlyoffice.connections edit=0, view=0`。
- 变更前备份：`backups/pre-0.10.3-20261223-094551`（231M，DB 一致性快照 quick_check ok + config/generated/installed-state/catalog/容器基线）。

## 3. 执行

1. **r17/r19 并存**：`docker load` r19 镜像 → `docker create` + `docker cp` 提取 `/var/www/onlyoffice/documentserver/sdkjs-plugins/officecli-1.0.156-session.16-r19` 拷入运行中 ONLYOFFICE 容器（保留 r17）→ 容器内 HTTP 探测两版 `config.json` 均 200、`adapter.js` 均 2669B。
2. **主服务**：`ai-agent-deploy update-service ai-agent --image <0.10.3 tar>` → `stage: verified`，4/4 检查通过，自动保存停服快照。
3. **ONLYOFFICE**：`update-service onlyoffice --image <r19 tar>` → `stage: verified`，8/8 检查通过（`officecli-1.0.156-session.16-r19` HTTP 200、18 字体名/32 文件、gzip+vary）。
4. **版本登记**：installed-state.json `productVersion` 0.10.1.1→0.10.3（CLI 无此维护命令，改前备份）。

注：docx-rewriter 侧车在升级前基线中已不存在（0.10.3 交付文档亦无该服务），无需对齐。

## 4. 验收

| 项 | 结果 |
|---|---|
| `verify --scope all` | **ok: true，20/20 全过**（含 edge.endpoint.crt-policy，12-23 前已对齐模板） |
| DB | quick_check ok，26 迁移不变 |
| AllFonts.js | `cc7c4bbf4403bfc7cf7237140c9a34a18d405c76107fb6c809b558060a3d5456`，与基线一致 |
| `/downloads/cli.json` | 200，version `0.2.56` |
| `/api/openapi.json` | 200，**523 路径**（0.10.3 口径） |
| 功能冒烟 | health 200 / 登录 200 / 工作空间 20 / files/tree success / 技能状态（ai-agent-master `7ba7ec44`、gdmp-master `d4b7093a`） |
| 工具包 | 7 项全 enabled；0.10.3 bootstrap 的 browser.zip（`ab4ecaaf…`）与 publishUrl.zip（`bc7b5b5f…`）与已装一致，无需更新 |
| 回退材料 | 旧镜像 `20261220.1797744166-amd64`、r17 Office 镜像、DB 一致性快照、`update-service --rollback` |

## 5. 遗留（按需，不阻塞）

- 共享软件目录仍为现场 22 项旧基线（含现场自定义 python-docx/python-pptx）；0.10.3 交付 `20261222.standard.1` 为 26 项（本版仅更新 browser 1.3.2 与 node.ai-agent-cli 0.2.56），指南口径「已有实例按需在线增量」，未改动现有卷。
- 13 项治理 Skill ZIP（新增 agent-supervisor、understand-agent-and-restrain-yourself）属实例内置技能同步范畴，本次未做 Skillshub 侧同步。
