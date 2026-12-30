# AI Agent Master v2.2.0 — Product 0.10.0 / 0.10.0.3 适配

- 发布日期：2026-12-15
- 版本类型：MINOR（平台基线适配 + 运维知识更新，不新增产品能力声明）
- Tag 目标：`skill-v2.2.0`
- 兼容状态：skill 2.2.0 × platform 0.10.0 / 0.10.0.3 → `DOCUMENTED`（平台升级 VERIFIED；技能运行时复测 PENDING）

## 为什么发布

本地 `dev-a-next` 实例于 2026-12-14 从 Product 0.9.3 升级到 **0.10.0 + 0.10.0.3 主镜像补丁**，数据库 `021_async_invocation_actor` → `022_workspace_project_registry`，ONLYOFFICE `r5-fonts3` → `r8-fonts3`（r14 插件），维护 CLI 升到 Deploy 0.6.22 / Image 0.5.54。技能包中锁在 0.9.3 的兼容矩阵、升级/回滚 runbook、环境基线与参考文档需要按实测过程同步，否则会给出错误的版本与回退口径。

## 主要变更

- **兼容矩阵**：当前平台版本改为 `0.10.0`，`verified_build` 改为 `20261210.1796932157`，新增 `verified_patch` / `verified_database` / `verified_platform_base` / `verified_cli`；矩阵新增 2.2.0 × 0.10.0 行（DOCUMENTED）。
- **升级 runbook**：`runbooks/upgrade.md` 按实机两步升级重写，含 CLI 依赖离线解析（`ajv` 等）、5 份 Compose + 1 份 ENV 的完整顺序、DB 022 迁移验收、`verify --scope onlyoffice` 8/8 与 `--scope all` 19/20、`edge.endpoint.crt-policy` 既有差异、`productVersion` 人工同步。
- **回滚 runbook**：明确 021 → 022 有真实迁移，**镜像回退不等于数据库回退**；回到 0.9.x 须停写并恢复停服 SQLite 快照。
- **基线与参考**：`environment-baseline.md`、`platform-architecture.md`、`deployment-guide.md`、`deployment / health-check / install / restart` 等全部对齐 0.10.0；0.9.3 内容仅在历史路径中保留。
- **审计证据**：新增 `audit/platform-upgrade-0.10.0-20261214.md`，逐项记录升级前状态、备份、介质校验、两步 apply、数据库迁移、验收结果与回退点。
- **版本一致性**：`VERSION` / `manifest.yaml` / `package.json` / `dist/VERSION` / `dist/manifest.yaml` 五处统一为 2.2.0，checksums 重新生成。

## 兼容矩阵

| 技能版本 | 平台版本 | 状态 | 说明 |
|---|---|---|---|
| 1.0.0 / 1.1.0 / 2.0.0 / 2.1.0 | 0.9.3 | VERIFIED（历史） | 历史基线，见旧 Release Notes 与 `audit/platform-audit.md` |
| 2.2.0 | 0.10.0 / 0.10.0.3 | DOCUMENTED | 平台升级 VERIFIED（`audit/platform-upgrade-0.10.0-20261214.md`）；技能运行时在该平台未复测 → PENDING |
| 任一 | 其它版本 | PENDING | 禁止高风险操作 |

## 已知限制

- 技能在 0.10.0 上的上传 / 发现 / 工作空间加载尚未复测；完成前不得宣称已 VERIFIED。
- `agent_invocation` 仍 BLOCKED（模型上游不可达，非技能缺陷）。
- `verify --scope all` 的 `edge.endpoint.crt-policy` 为升级前已有差异，不作为回归；未经审批不改 edge 配置。
- 外部网络可达性未验证；GPUStack Key 需在真实环境轮换。

## 安装 / 升级

```bash
npm install -g github:zhubao315/ai-agent-master#skill-v2.2.0
ai-agent-master --check-only
```
