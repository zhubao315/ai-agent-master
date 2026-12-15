# 升级（0.9.x → 0.10.0 / 0.10.0.3，两步升级）

> 证据：`audit/platform-upgrade-0.10.0-20261214.md`（2026-12-14 本地 `dev-a-next` 实机升级记录）、`references/upgrade-guide.md`。升级为高风险变更：审批 + 维护窗口 + 全量备份 + 每步验收；**先主镜像、验收，再 ONLYOFFICE**，数据库迁移由工具在主镜像启动时自动完成。命令中的占位符必须从现场 `installed-state.json` 取，不要照抄示例。

## 1 适用版本
- 目标 Product **0.10.0** 完整包 + **0.10.0.3 主镜像补丁**（当前推荐）：完整包程序 `20261209.1796843355-<arch>`（源码 `c63d8c85…`），补丁镜像 `ai-agent:20261210.1796932157-<arch>`（源码 `64c9861b…`）。
- ONLYOFFICE `9.4.0-session.16-r8-fonts3-<arch>`（r14 插件 `officecli-1.0.156-session.16-r14`）；Caddy `2.11.4-alpine`（现场可为更高小版本）、Quse `1.0.24-20260911.1789148529` 沿用。
- 数据库 **`022_workspace_project_registry`**（由 `021_async_invocation_actor` 迁移，**本次有真实迁移**）；平台基础 `20261210.standard.1`（24 项：9 应用 / 11 Node / 4 Python）。
- 维护 CLI：Deploy **0.6.22** / Image **0.5.54** / Software **0.8.0**（客户端与共享 CLI 0.2.42 沿用）。
- 0.10.0 引入 `sandbox-execd` v2 单守护进程、内置 Skill / Agent 与 6 类 Copilot、20 坐席默认参数基线；0.10.0.1 修复 Studio 菜单与问卷工具链，0.10.0.2 幂等迁移 0.9.x 项目 / 会话 / 工具选择，0.10.0.3 增加执行单元配套服务、AgentHub `unitServices` 与 Canvas `0.2.191`。
- 历史路径：0.9.2(.x) → 0.9.3（无数据库迁移、fonts3 r5）见 `references/upgrade-guide.md` §4；旧版本须先按历史路径逐级进入基线，不跳级。

## 2 操作环境
- 同宿主双引擎；主引擎执行单服务镜像替换，Sandbox 引擎与平台基础不动。
- 项目名 / `--compose-file` / `--env-file` 的唯一权威来源是 `<AI_AGENT_DATA_ROOT>/installed-state.json` 的 `target`，按原顺序传齐**全部**文件（本次实例为 5 份 Compose + 1 份 ENV），**不使用 `--fast`**。
- 新 CLI 为自包含 Node 包，运行时依赖（`ajv`、`ajv-formats`、`tar-stream`、`yaml`）需从包内 `host-tools/npm-cache` 离线安装；缺依赖会报 `ERR_MODULE_NOT_FOUND`。

## 3 风险等级
- **高**：重建容器、数据库 021 → 022 迁移、备份空间（`/data` 曾 80%）、双网定制覆盖键冲突、字体缓存重建。
- `verify --scope all` 的 `edge.endpoint.crt-policy`（`/crt/root.crt` 期望 404、实测 200）是升级前已存在的 client-trust 策略差异，**不是本次回归**；未经审批不要改 edge 配置。

## 4 前置条件
- [ ] 审批、维护窗口、活动任务清零（查 `async_invocation_jobs` 全部 `completed`），记录当前镜像 / DB / 字体 / 任务状态。
- [ ] 全量备份：`DOCKER_CONTEXT=default ai-agent-deploy backup --full-backup --config "$INSTANCE_CONFIG"`；另备份 `installed-state.json`、`config/`、`generated/`、`runtime/tool-extensions/`、`tool-extensions.sqlite`。
- [ ] 介质校验：完整包外层 `.tar.sha256`（amd64 `cdb86c17…` / arm64 `f41d428f…`）与 0.10.0.3 主镜像 tar（amd64 `786af1ef…` / arm64 `d522defc…`）、ONLYOFFICE r8 tar（amd64 `384fe15c…`）逐项 OK。
- [ ] CLI 就位并校验版本：`ai-agent-deploy --version` = 0.6.22、`ai-agent-image --version` = 0.5.54。
- [ ] dry-run：先在不承载业务的实例演练完整两步。

## 5 需要检查的信息
- `DOCKER_CONTEXT=default ai-agent-deploy status --config "$INSTANCE_CONFIG" --json`（镜像、`state.productVersion`、`phase`、`pending`、四服务健康）。
- `installed-state.json` 的 `target.projectName` / `projectDirectory` / `composeFiles` / `envFiles`。
- SQLite：`schema_migrations` 最新记录应为 `021_async_invocation_actor`；`PRAGMA quick_check`。
- 若启用双网 / 中文字体：确认覆盖键与同步脚本路径。

## 6 具体操作
1. 备份与记录 → 2. 介质校验与 CLI 依赖修复 → 3. **第一步**只更新 `ai-agent` 主镜像（工具自动保存停服 SQLite 快照并迁移到 022）→ 4. 验收主服务（镜像 / 健康 / DB 022 + `quick_check`）→ 5. **第二步**同组 Compose/ENV 只替换 `onlyoffice` 到 r8-fonts3，**保留数据与字体卷** → 6. `ai-agent-deploy verify --scope onlyoffice --json` 8 项全通过 → 7. 全量 `verify --scope all --json` → 8. 更新 `installed-state.json` 的 `productVersion` 为 `0.10.0`（工具不会自动改）→ 9. 清理介质并登记台账。
- 两个服务**绝不放进同一次 `apply`**；各自留 `last-operation.json` 与本次镜像归档用于回退。

## 7 实际命令
```bash
# 0) 现场状态与备份
DOCKER_CONTEXT=default ai-agent-deploy status --config "$INSTANCE_CONFIG" --json
DOCKER_CONTEXT=default ai-agent-deploy backup --full-backup --config "$INSTANCE_CONFIG"
# 从 installed-state.json 取真实参数（保持 composeFiles 顺序）
python3 - "$INSTANCE_ROOT/installed-state.json" <<'PY'
import json,pathlib,shlex,sys
t=json.loads(pathlib.Path(sys.argv[1]).read_text())["target"]
print("--project-name",shlex.quote(t["projectName"]),"\\")
print("--project-directory",shlex.quote(t["projectDirectory"]),"\\")
for f in t["composeFiles"]: print("--compose-file",shlex.quote(f),"\\")
for f in t["envFiles"]: print("--env-file",shlex.quote(f),"\\")
PY

# 1) 新 CLI 依赖离线解析（如报 ERR_MODULE_NOT_FOUND: ajv）
cd /data/host-tools/ai-agent-cli-0.10.0
npm install --offline --cache /data/ai-agent-next/npm-cache --no-audit --no-fund --loglevel=error
ai-agent-deploy --version   # 0.6.22
ai-agent-image --version    # 0.5.54

# 2) 校验 0.10.0.3 主镜像归档
cd /data/ai-agent-product-distribution/components/ai-agent-0.10.0.3-linux-amd64
sha256sum -c 20261210.1796932157-amd64.tar.sha256

# 3) 第一步：只更新主服务（五份 Compose + 一份 ENV 按现场原顺序）
DOCKER_CONTEXT=default ai-agent-image apply \
  --image "$PWD/20261210.1796932157-amd64.tar" \
  --project-name <项目名> --project-directory "$INSTANCE_ROOT" \
  --compose-file <原顺序全部 compose> --env-file <原 env> --service ai-agent

# 4) 主服务验收
DOCKER_CONTEXT=default ai-agent-deploy status --config "$INSTANCE_CONFIG" --json
python3 -c "import sqlite3;c=sqlite3.connect('file:<主库>?mode=ro',uri=True);print(c.execute('select * from schema_migrations order by rowid desc limit 1').fetchone(),c.execute('pragma quick_check').fetchone())"

# 5) 第二步：只更新 ONLYOFFICE 到 r8-fonts3（同一组 Compose/ENV）
DOCKER_CONTEXT=default ai-agent-image apply \
  --image /data/ai-agent-product-distribution/components/onlyoffice-agent-0.10.0-linux-amd64/9.4.0-session.16-r8-fonts3-amd64.tar \
  --project-name <项目名> --project-directory "$INSTANCE_ROOT" \
  --compose-file <原顺序全部 compose> --env-file <原 env> --service onlyoffice

# 6) 验收
DOCKER_CONTEXT=default ai-agent-deploy verify --config "$INSTANCE_CONFIG" --scope onlyoffice --json
DOCKER_CONTEXT=default ai-agent-deploy verify --config "$INSTANCE_CONFIG" --scope all --json
```
`<主库>` 在本次实例为 `/var/lib/docker/volumes/ai-agent-dev-a-next-sqlite-data/_data/ai-agent.sqlite`（容器内路径 `/data/ai-agent-next/runtime/db/ai-agent.sqlite`）。

## 8 预期结果
- 四服务 running；`ai-agent` / `onlyoffice` / `quse-gateway` healthy。
- 数据库最新迁移 `022_workspace_project_registry`，`quick_check = ok`；`phase=installed`、`pending=null`。
- ONLYOFFICE 专项验收 8/8：容器健康、0 编辑连接、`/healthcheck` 200、gzip、18 字体名称 / 32 文件、r14 插件 HTTP 200。
- 全量验收 19/20；唯一失败允许为 `edge.endpoint.crt-policy`（见 §3），需在报告中说明为既有差异。
- `installed-state.json` 的 `productVersion` 更新为 `0.10.0`。

## 9 验收标准
- [ ] 两步各自验收通过；主服务探针、登录、模型实际发消息、Office 三格式编辑保存重开通过。
- [ ] 原项目 / Agent / Workspace / 私有依赖 / 派生项目文件保留；`me` 密码未改；字体与双网（如启用）已恢复。
- [ ] 数据库 022 与停服快照路径已记录；`productVersion` 已同步；未完成项登记。

## 10 失败处理
| 现象 | 处置 |
|---|---|
| `ERR_MODULE_NOT_FOUND: ajv` | 在 CLI 目录用包内 `npm-cache` 离线 `npm install`，不要联网安装 |
| `finish the pending operation with the same image combination` | 用同一份介质/组合跑完 pending，不换参数 |
| `ai-agent.env key is product-managed: DOCX_SERVER_URL` | 双网覆盖键冲突：备份后临时清空 env → apply → 恢复 → `reapply-docx-dualnet.sh` + 字体同步 |
| 字体列表未更新 | 容器 recreate 丢缓存，重跑字体同步脚本 |
| `edge.endpoint.crt-policy` FAIL | 核对是否为既有 `/crt/root.crt` 策略；未经审批不改 edge |
| 数据库迁移失败 | 保留现场，用工具保存的停服 SQLite 快照按回滚流程恢复，再修因重跑 |

## 11 回滚步骤
- 两个服务**各自单独回退**：`ai-agent-image rollback --image <该服务旧镜像归档>` 配同一组 Compose / ENV；主镜像回退不影响 ONLYOFFICE，反之亦然。
- **镜像回退 ≠ 数据库回退**：0.10.0 已把 021 迁移到 022，旧程序不能读 022 库。回退到 0.9.x 必须**先停写**，恢复本次升级前 SQLite 快照（工具保存在 `.ai-agent-image/<project>/<operationId>/ai-agent.sqlite`），再把 `installed-state.json` 的 `productVersion` 改回 `0.9.3`。此操作会舍弃快照后写入，须审批。
- 回退后重跑双网重应用与字体同步，并执行 `health-check.md` 全部探针。

## 12 操作记录
| 时间 | 原版本→目标 | 备份目录 | 第一步结果 | 第二步结果 | DB/字体验收 | 审批人 | 回退点 |
|---|---|---|---|---|---|---|---|
| 2026-12-14 | 0.9.3 → 0.10.0 + 0.10.0.3 | `/tmp/opencode/portal-audit/ai-agent-pre-010-backup-20261214-183551` | PASS | PASS | 022 / 8of8 | — | `.ai-agent-image/<project>/<operationId>/` |
