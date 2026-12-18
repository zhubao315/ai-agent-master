# 环境基线

> **证据状态**：已验证（2026-11-24 资源实读；2026-12-14 平台升级与验收，见 `audit/platform-upgrade-0.10.0-20261214.md`）｜代码推导（随包文档版本基线）｜待确认（内核小版本、驱动精确版本、License 状态）｜不适用（无）。
>
> 采集只读；禁止在基线上直接做变更。每次任务先复核，数据会漂移。

## 1. 主机资源（实测）

| 项 | 实测值 |
|---|---|
| 内核 | Linux 7.0.0-43-generic |
| CPU | 128 核 |
| 内存 | 总 499 GiB，已用 408 GiB，可用 91 GiB |
| GPU | 7× NVIDIA GeForce RTX 4090，每卡约 49140 MiB |
| 磁盘 `/` | 1.8T，已用 532G（32%），可用 1.2T |
| 磁盘 `/data` | 1.8T，已用 1.3T（**80%**），可用 343G |
| 容器运行时 | Docker + Docker Compose v5.5.1；独立 Sandbox 引擎 |

> `/data` 已用 80%，安装/备份/解包前必须复查余量（风险 R5）。

> **内核要求**：Product **0.10.x 要求宿主内核 ≥ 5.6**（Sandbox 文件通道 `sandbox-execd` 依赖 openat2；≤ 0.9.x 无此依赖）。本机 `7.0.0-43-generic` 满足（VERIFIED）；4.19 系内核宿主的故障模式与处置见 `references/troubleshooting.md` §7，机械判定跑 `scripts/check-dependencies/check.py`。

## 2. GPU 瞬时状态（实测）

每卡显存占用（MiB）：`52 / 27192 / 23926 / 47923 / 25140 / 46304 / 47891`；GPU 利用率 0%（采样瞬时）。部分卡 >47GB，高占用 → **不要在此机启动新推理负载做测试**（风险 R7）。

## 3. 产品运行时版本（已验证）

- 版本：**0.10.0**（当前主镜像补丁 **0.10.0.3**，2026-12-14 实机升级）
- 主镜像：`ai-agent:20261210.1796932157-amd64`，源码 `64c9861b…`（完整包程序 `20261209.1796843355`，源码 `c63d8c85…`）
- 五容器：server/docx-rewriter 同主镜像；edge `caddy:2.11.9-alpine`；onlyoffice `onlyoffice-agent:9.4.0-session.16-r8-fonts3-amd64`；quse `quse-gateway:1.0.24-20260911.1789148529-amd64`
- 数据库：`022_workspace_project_registry`（由 `021_async_invocation_actor` 迁移，`PRAGMA quick_check = ok`）
- 平台基础：`20261210.standard.1`（24 项：9 应用 / 11 Node / 4 Python）
- `sandbox-execd` v2 单守护进程；内置 Skill / Agent 与 6 类 Copilot；20 坐席默认基线
- License：2026-11-24 实测 active / 到期 2026-11-28；**现已过期，状态待确认**，变更前须重新核对

## 4. 关键路径（已验证）

| 路径 | 用途 |
|---|---|
| `/data/ai-agent-next/runtime/db/ai-agent.sqlite` | AI-Agent 主库 |
| `/data/ai-agent-next/runtime/public-skills/records/*.json` | 23 条公共技能记录 |
| `/data/ai-agent-next/runtime/skillshub/users/me/myskills/<skillName>` | 私有技能安装位置（实测返回） |
| `/run/docker-sandbox/api/docker.sock` | Sandbox 引擎 socket |
| `/run/ai-agent/engine-id` | License 身份文件（代码推导） |
| `/usr/local/libexec/ai-agent-sandbox-network` | 沙箱网桥脚本 |

## 5. 状态单元（已验证）

- active/running：五产品容器、`ai-agent-hugo.service`、`gdmp-site-hugo.service`、`ai-agent-incident-containment-20261115.service`、双 Sandbox 引擎与代理。
- inactive：`ai-agent-dev-a-next-maintain.service`（path 单元触发）。

## 6. 证据边界

- 无产品源码仓库；版本/路径结论来自运行实例与随包文档，不是源码走读。
- 随包文档写 Caddy 为 `2.11.4-alpine`，运行时为 `2.11.9-alpine`，差异**待确认**（以运行时为准记录）。
- 默认模型 `glm-5.3-flash-local` / `http://192.168.1.3:18087/v1` 为审计时实测，但随包文档记该上游 11-05 停止 —— **待确认**，变更前须用 `/api/health` 和模型管理页复核。
