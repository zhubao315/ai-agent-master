# 生命周期治理（部署 / 升级 / 灰度 / 回滚 / 备份恢复）

> **证据状态**：`CODE_DERIVED`（升级/回滚/备份步骤来自随包文档与 `audit/`）｜`ASSUMED`（灰度/分批策略为本技能建议，平台原生灰度能力未取得证据）｜`PENDING`（现网变更窗口、审批单、备份实际内容）｜`NOT_APPLICABLE`（源码级发布流水线——无产品源码仓库）。
> 生产默认只读；所有写操作按 `ENGINEERING_STANDARDS.md` §4/§5 分级审批。

## 1 适用场景

- 平台版本升级（0.9.x → 0.10.0 / 0.10.0.3 两步，历史 0.9.2→0.9.3 见升级指南）、技能安装/更新/卸载、模型与服务变更。
- 变更前的备份、变更后的验收、失败时的回滚与再次变更。

## 2 阶段门禁

| 阶段 | 门禁 | 证据 | 参考 |
|---|---|---|---|
| 识别 | 目标必须是产品实例 38060/8060，不是 9090 文档站；版本与 manifest 比对 | `audit/platform-audit.md` | `references/environment-baseline.md` |
| 计划 | 变更单、影响面、窗口、回退点；HIGH 操作须全量备份 | `ENGINEERING_STANDARDS.md` | `runbooks/upgrade.md` |
| 演练 | 测试实例两步升级、单服务回退、Sandbox 重启两轮 | 演练记录 | `runbooks/restart.md`、`rollback.md` |
| 执行 | 每步验收；两服务不放同一次 apply；`--compose-file` 按原顺序传齐；不用 `down -v` | `installed-state.json#target` | `runbooks/upgrade.md` |
| 验收 | 三探针、登录、真实发消息、Office 编辑保存、Workspace/Preview、字体与双网 | 验收记录 | `runbooks/health-check.md` |
| 回滚 | 两服务各自单独回退；镜像回退不等于数据库回退；`restore` 替换不合并 | 备份 manifest | `runbooks/rollback.md`、`backup-restore.md` |
| 归档 | 证据写入操作记录表；更新 FDE 与证据账本 | 操作记录 | `ENGINEERING_STANDARDS.md` |

## 3 灰度 / 分批（ASSUMED）

- 平台原生灰度发布能力**未取得证据** → `NOT_APPLICABLE`，不得虚构控制台开关。
- 可采用的受控路径（建议，需平台 owner 审批）：先在测试/临时工作空间安装与验证 → 再对生产实例执行；多实例场景逐台升级、逐台验收（参考 GDMP 多实例模式的通用做法，但不跨包照搬命令）。
- 技能更新采用 `overwrite=true` 前须备份旧 `contentHash` 与介质；公共技能不得触碰。

## 4 技能包自身生命周期

- 版本：`VERSION`/`manifest.yaml`/`package.json`/`dist/*` 五处一致；历史 tag `skill-v1.0.0` 不改写。
- 升级前记录旧版本，升级后运行 `deploy/verify-install.sh` 与验证框架；失败则恢复上一版本介质。
- 卸载仅删除本技能，回滚私有技能用 `DELETE /api/skillshub/private/{skillName}`，复查公共技能计数。

## 5 自动化测试与验收

| 测试 | 状态 |
|---|---|
| 变更门禁标记存在性（审批/备份/dry-run） | 静态检查 |
| 升级/回滚步骤文档引用完整性 | 静态检查 |
| 包版本五处一致 | 静态检查 |
| 真实升级/回滚/恢复演练 | NOT_TESTED（需授权环境） |

**验收条件**：每个阶段有对应证据文件与记录；`PENDING` 项不被当作已通过；未演练项明确标记 NOT_TESTED。
