# 平台升级审计：0.9.3 → 0.10.0 / 0.10.0.3（2026-12-14）

> **证据状态**：VERIFIED（本地 `dev-a-next` 实例实机执行，CLI 输出与 SQLite 实测）。
> **范围**：`/data/ai-agent-next`（`deploymentId: dev-a-next`），主 Docker context `default`。
> **纪律**：先备份、先确认无活动任务、两步热更新、每步验收；外部网络可达性不在本报告范围。

## 1. 升级前状态（实测）

| 项 | 值 |
|---|---|
| 产品版本 | `productVersion: 0.9.3`，`phase: installed`，`pending: null` |
| 主镜像 | `ai-agent:20261128.1795854353-amd64` |
| ONLYOFFICE | `onlyoffice-agent:9.4.0-session.16-r7-fonts3-amd64` |
| 其它 | `caddy:2.11.9-alpine`、`quse-gateway:1.0.24-20260911.1789148529-amd64` |
| 数据库迁移 | 最新 `021_async_invocation_actor`（2026-11-18T09:38:51.754Z） |
| 平台基础 | `20261023.frontend-runtime.1`（imageId `sha256:5e088868…`） |
| 异步任务 | `async_invocation_jobs` 4 条全部 `completed`，无活动 Turn |

## 2. 备份与前置（PASS）

- 备份目录：`/tmp/opencode/portal-audit/ai-agent-pre-010-backup-20261214-183551`（940K，含 `installed-state.json`、`config/`、`generated/`、`runtime/tool-extensions/`、`status-before.json`）。
- 全量备份：`ai-agent-deploy backup --full-backup`；`status --json` 已留档。
- 维护 CLI：新包 `/data/host-tools/ai-agent-cli-0.10.0`，软链切换前记录 `/tmp/opencode/portal-audit/cli-links-before.txt`。
- 依赖修复：新 CLI 首次报 `ERR_MODULE_NOT_FOUND: ajv`；在 CLI 目录执行 `npm install --offline --cache /data/ai-agent-next/npm-cache --no-audit --no-fund --loglevel=error` 后解析 `ajv` / `ajv-formats` / `tar-stream` / `yaml`（21 包，698ms）。
- 版本确认：Deploy `0.6.22`、Image `0.5.54`、Software `0.8.0`（software 沿用旧包）。

## 3. 介质校验（PASS）

| 介质 | 校验 |
|---|---|
| 0.10.0 完整包 amd64 | 3,899,547,136 B，`cdb86c17778a466d134852a3d17af32706f49aad5f847a1a32194532bb9dc1e1` |
| 0.10.0 完整包 arm64 | 3,885,648,896 B，`f41d428f326d88563c4716611993dc6dace16e7a4c81ef3577db844226015491` |
| 0.10.0.3 主镜像 amd64 tar | `20261210.1796932157-amd64.tar: OK`，`786af1efa218acd9f933a30218f4f82825fd5b70d1cfabf1ad53225c4b4e90c4` |
| ONLYOFFICE r8 amd64 tar | `9.4.0-session.16-r8-fonts3-amd64.tar: OK`，`384fe15cf18c1b75b602384cd6c5ecdb45465fd792a823cbfa2b81df3332b360` |

## 4. 第一步：主服务（PASS）

- `ai-agent-image apply --service ai-agent` 退出码 0：`ai-agent:20261128.1795854353-amd64 → ai-agent:20261210.1796932157-amd64`。
- 操作记录：`/data/ai-agent-next/.ai-agent-image/ai-agent-dev-a-next/ai-agent/last-operation.json`（id `911b015c-cfab-4c53-86e4-129038f8ab52` action `apply`）。
- 工具自动保存停服 SQLite 快照（位于 `.ai-agent-image/<project>/<operationId>/ai-agent.sqlite`）。
- 数据库自动迁移：`022_workspace_project_registry`（2026-12-14T10:37:20.912Z），`PRAGMA quick_check = ok`。

## 5. 第二步：ONLYOFFICE（PASS）

- `ai-agent-image apply --service onlyoffice` 退出码 0：`r7-fonts3 → r8-fonts3`，数据与字体卷保留。
- 操作记录：`/data/ai-agent-next/.ai-agent-image/ai-agent-dev-a-next/onlyoffice/last-operation.json`。
- `verify --scope onlyoffice --json`：`ok: true`，8/8 全通过——容器运行 + 健康、0 编辑连接、`/healthcheck` 200、`api-js` 200（65,363 B）、gzip + vary、18 字体名称 / 32 文件（YaHei / DengXian regular + bold）、`officecli-1.0.156-session.16-r14` HTTP 200；`errors: null`、`warnings: null`。

## 6. 全量验收（19/20，允许差异）

- `verify --scope all --json`：20 项中 19 项通过；唯一失败 `edge.endpoint.crt-policy`：`internal TLS /crt/root.crt expected 404, got 200`。
- 实测 `https://192.168.1.3:8060/crt/root.crt` 返回 200、`/crt/ca.crt` 返回 404；edge 容器 Caddyfile 含 `handle_path /crt/*` 并允许 `/root.crt` 下载。该 edge 容器本次**未改动**，属升级前已存在的 client-trust 策略差异，**不是升级回归**；未经审批不改 edge 配置。
- 入口冒烟：`8060` 302、`8061` 302、`8062` 200（`8059` 000，未监听）。

## 7. 最终状态（PASS）

| 项 | 值 |
|---|---|
| `productVersion` | `0.10.0`（人工同步 `installed-state.json`，工具不会自动改） |
| 服务 | edge running；ai-agent / onlyoffice / quse-gateway healthy |
| 镜像 | `ai-agent:20261210.1796932157-amd64`、`onlyoffice-agent:9.4.0-session.16-r8-fonts3-amd64`、Caddy 2.11.9、Quse 1.0.24 |
| 数据库 | `022_workspace_project_registry`，`quick_check = ok` |
| `phase` / `pending` | `installed` / `null` |

## 8. 回退点与遗留

- 回退：两次 `ai-agent-image apply` 各留 `last-operation.json` 与旧镜像归档；主服务另有停服 SQLite 快照。
- **镜像回退不等于数据库回退**：回到 0.9.x 须停写并恢复 021 快照，且把 `productVersion` 改回 `0.9.3`。
- 人工验收：从真实客户端打开、编辑、保存并重新打开文档；确认 Copilot 插件可用。
- 外部网络可达性未验证（用户侧连接被拒、本机正常）；GPUStack Key 仍需真实环境轮换。
