# 升级指南

> **证据状态**：已验证（2026-12-14 本地 `dev-a-next` 从 0.9.3 升级到 0.10.0 + 0.10.0.3 的实测记录，见 `audit/platform-upgrade-0.10.0-20261214.md`）｜代码推导（随包文档 `config/upgrade`、`deploy/tools`、`architecture/system` 版本基线）｜待确认（现场 `installed-state.json` 的 compose/env 顺序、模型上游）｜不适用（源码级 Diff → Skill 自动更新——无源码仓库）。
>
> 生产只读默认；升级需审批 + 维护窗口 + 全量备份。以下为导引，逐步命令以 `runbooks/upgrade.md` 与官方更新手册为准。

## 1. 当前状态与升级目标（已验证）

- 现场已在 **0.10.0 + 0.10.0.3 主镜像补丁**（主镜像 `20261210.1796932157-<arch>`，源码 `64c9861b…`，ONLYOFFICE `9.4.0-session.16-r8-fonts3` + r14 插件）。**升级前必须先核对现场版本**，不要把本文件误当作「尚未升级」的指令。
- 0.10.0 相对 0.9.3 的变化（已验证 / 代码推导）：数据库 `021_async_invocation_actor` → `022_workspace_project_registry`；`sandbox-execd` v2 单守护进程；内置 Skill / Agent 与 6 类 Copilot；20 坐席默认参数基线；平台基础 `20261109.standard.2`（20 项）→ `20261210.standard.1`（24 项）；ONLYOFFICE r5-fonts3 → r8-fonts3（r14 插件）；CLI Image 0.5.52 / Deploy 0.6.20 → 0.5.54 / 0.6.22。
- 补丁：0.10.0.1 修复 Studio 菜单与问卷工具链；0.10.0.2 幂等迁移 0.9.x 项目 / 会话 / 工具选择；0.10.0.3 增加执行单元配套服务、AgentHub `unitServices`、Canvas `0.2.191`（当前推荐主镜像）。

## 2. 标准路径：0.9.x → 0.10.0 / 0.10.0.3（已验证）

**分两步，不把两个服务放同一次 apply**（各自留验收与回退点）：

1. **备份并记录**：全量备份 + 备份 `installed-state.json` / `config/` / `generated/` / `runtime/tool-extensions/`；确认活动任务为 0；记录主镜像、ONLYOFFICE 镜像、数据库版本、`target`。
2. **介质校验与 CLI**：校验完整包与 0.10.0.3 主镜像 tar、ONLYOFFICE r8 tar 的 SHA256；新 CLI 若缺 `ajv` 等依赖，用包内 `host-tools/npm-cache` 离线安装。
3. **第一步：`ai-agent-image apply` 只换主服务**（全部 Compose + ENV 按原顺序传齐，**不用 `--fast`**）：工具自动保存停服 SQLite 快照并执行 021 → 022 迁移。
4. **验收主服务**：核对镜像 / 健康 / `schema_migrations` 最新为 `022_workspace_project_registry` 且 `quick_check = ok`；`phase=installed`、`pending=null`。
5. **第二步：单独换 ONLYOFFICE**（同一组 Compose/ENV，只替换 `onlyoffice`，**保留数据与字体卷**）：`verify --scope onlyoffice --json` 应 8/8 通过（含 r14 插件与 18 字体名称 / 32 文件）。
6. **全量验收**：`verify --scope all --json`；允许唯一失败 `edge.endpoint.crt-policy`（`/crt/root.crt` 200 vs 期望 404），属升级前已有的 client-trust 策略差异，不是回归。
7. **同步状态**：把 `installed-state.json` 的 `productVersion` 改为 `0.10.0`（工具不会自动改）。
8. **回退准备**：两服务各自单独回退；数据库回退须停写并恢复升级前 SQLite 快照，见 `rollback-guide.md`。

## 3. 关键纪律（已验证 / 代码推导）

- 项目名 / Compose / ENV 必须从 `<DATA_ROOT>/installed-state.json` 的 `target` 取，**不要凭印象拼**；`--compose-file` 按原顺序传全部，漏一份启动前配置比对会拒绝。
- 停服务用 `docker compose ... stop`（保留容器），**不要 `down -v`**。
- `ai-agent-deploy apply --release` 用完整 release 组合，**不会自动包含现场独立升级过的版本** → 有现场独立升级时可能误降级，慎用。
- 主镜像更新**不覆盖共享软件目录**；平台基础 24 项只用于新装。
- 顺序：先更新镜像，再更新 ZIP（反了会被镜像覆盖）→ 工具管理确认加载 → 改参数 → 测试 Workspace 验证。

## 4. 历史路径（代码推导，仅在现场版本落后时使用）

- **0.9.2(.x) → 0.9.3**（历史基线）：主镜像 `20261121.1795273330-<arch>`、ONLYOFFICE `9.4.0-session.16-r5-fonts3`、数据库沿用 `021`（无新迁移）、平台基础 `20261109.standard.2`（20 项）；纳入 0.9.2.1 安全补丁与沙箱修复 `733142e97`；两步升级后回到当前基线，再按 §2 升 0.10.0。
- 0.9.1→0.9.2、0.9.0→0.9.1（020→021 迁移）、0.8.8→0.9.0、0.8.6/0.8.7→0.8.8 等见随包 `config/upgrade` 文档，按序逐级进入基线，**不跳级**。0.2.x/旧布局迁移走 `manual-upgrade`（无自动一键迁移）。

## 5. 不可完成项（已验证）

无产品源码仓库 → 任务书中的「源码级 Diff → Skill 更新」「在产品仓库加 CI」在当前仓库无法按原文实施（风险 R2），如实报告受阻，不在 docs 仓库伪造产品流水线。
