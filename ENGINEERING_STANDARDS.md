# 工程标准（ai-agent-master）

> 版本：1.1 · 生效版本：`skill v2.2.0` · 适用边界：本技能包是 AI-Agent 产品的**运维知识/安装技能**，不是产品源码仓库；生产默认只读。
> 本文件是证据口径、流程门禁与验证状态的唯一标准；`SKILL.md` 与 `manifest.yaml` 中的相关字段必须与之保持一致。

## 1. Evidence Ledger（证据账本）

### 1.1 统一状态（六态，必须原样使用）

| 状态 | 含义 | 允许的操作 | 原中文口径映射 |
|---|---|---|---|
| `VERIFIED` | 在授权环境实测/实读，有可复核证据 | 可作为操作依据 | 已验证 |
| `CODE_DERIVED` | 由配置、随包文档或运行时接口推导 | 可作判断依据，不得声称源码级审计 | 代码推导 / 文档推导 |
| `DOCUMENTED` | 仅来自产品/厂商文档，本地未验证 | 只能作为背景，不能直接执行 | （原散落在"已验证"中的文档口径） |
| `ASSUMED` | 显式假设，尚未验证 | 仅用于规划，执行前必须升级为 VERIFIED | （新增） |
| `PENDING` | 缺凭据/授权/证据，或复验未做 | **禁止作为操作依据**，必须报告受阻 | 待确认 / 受阻 |
| `NOT_APPLICABLE` | 当前环境不存在该对象 | 不生成命令，不虚构配置 | 不适用 |

### 1.2 账本条目格式

每条关键结论必须登记，字段：

```
id: EV-YYYYMMDD-NN
claim: <一句话结论>
status: VERIFIED|CODE_DERIVED|DOCUMENTED|ASSUMED|PENDING|NOT_APPLICABLE
evidence: [<仓库内路径:行号 或 授权环境的采集命令与输出摘要>]
captured_at: <ISO-8601>
review_by: <ISO-8601 或 触发条件>
owner: <角色，不写个人凭据>
confidence: high|medium|low
```

机器可读登记位于 `manifest.yaml#evidence_ledger`；新增结论先写账本，再写文档。`PENDING` 条目不得被引用为 runbook 的操作前提，除非 runbook 显式标注"待确认，先验证"。

## 2. FDE Context（项目上下文）

FDE = **Facts / Decisions / Evidence**。上下文必须包含：

- **Facts**：目标平台与端点（公开端点可写，内网拓扑用占位符）、已知版本与镜像、服务边界、资源基线。
- **Decisions**：当前兼容版本、只读默认、审批门槛、安装形态、不触碰的职责边界（GDMP 属于另一技能包）。
- **Evidence**：证据来源清单与边界（无产品后端源码 → 不做源码级审计；未发现向量库 → RAG 不适用；`agent_invocation` 仍 BLOCKED）。

机器可读上下文位于 `manifest.yaml#fde_context`。上下文变更（端点、版本、服务、依赖）必须先更新 FDE，再更新 SKILL.md/references/runbooks。

## 3. Runbook Schema（操作流程规范）

### 3.1 必备章节（12 节，顺序固定；标题允许同义别名）

| # | 章节 | 别名 |
|---|---|---|
| 1 | 适用版本 | 适用范围 |
| 2 | 操作环境 | 适用环境 |
| 3 | 风险等级 | 风险分级 |
| 4 | 前置条件 | — |
| 5 | 需要检查的信息 | 诊断步骤（只读先行） |
| 6 | 具体操作 | 操作步骤 |
| 7 | 实际命令 | 操作命令 |
| 8 | 预期结果 | — |
| 9 | 验收标准 | 成功判据 |
| 10 | 失败处理 | 故障处理 |
| 11 | 回滚步骤 | 回滚 |
| 12 | 操作记录 | 记录和验证 |

### 3.2 强制内容

- 头部必须声明证据来源、生产只读默认、变更审批要求。
- 凡不可逆操作（删除容器/卷、DROP/DELETE、覆盖配置、镜像 apply/rollback）必须出现"审批 + 备份 + dry-run"门禁标记。
- 命令中的未知值使用 `<占位符>` 并写明取值来源；不得编造具体 IP/Token/路径。
- 末尾记录表必须包含执行人、审批人、证据状态、回滚点。

新增 runbook 必须通过 `scripts/validate-skill/validate.py` 的章节检查后才可发布。

## 4. Risk Classification（风险分类）

| 等级 | 判据 | 示例 | 门禁 |
|---|---|---|---|
| `HIGH` | 不可逆、影响生产可用/数据、触碰安全边界 | 升级/回滚、删卷、DROP/DELETE、停用事件加固、切模型路由 | 书面审批 + 维护窗口 + 全量备份 + 测试环境演练 + 回退点；默认禁止 |
| `MEDIUM` | 可回退的配置/单服务变更、影响局部 | 重启单容器、改 env 参数、安装/卸载私有技能、改模型配置 | 审批 + 备份 + dry-run + 验收 |
| `LOW` | 纯只读采集、状态检查 | `nvidia-smi`、`docker ps`、`curl /api/health`、日志汇总 | 无需变更审批；不得输出凭据 |

风险条目登记于 `audit/risk-register.md`；`manifest.yaml#risk_classification` 提供结构化等级。风险等级与证据状态独立：证据不足时风险等级只能上调，不能下调。

## 5. Human Approval（人工审批）

默认策略：**生产环境只读**。写入操作必须先获得明确审批。

| 操作 | 等级 | 审批人（角色） | 必备前置 |
|---|---|---|---|
| 有计划升级/回滚 | HIGH | 变更审批人 + 平台 owner | 全量备份、测试环境演练、回退点、窗口 |
| 安装/更新/卸载私有技能 | MEDIUM | 技能 owner + 平台 owner | API 往返验证、公共技能计数基线、审批 |
| 重启/参数调整/模型切换 | MEDIUM | 值班负责人 | 日常备份、dry-run、业务冒烟方案 |
| 只读巡检/诊断 | LOW | 无 | 不输出凭据 |

审批记录写入 runbook 的"操作记录"表；无审批记录的操作一律报告"未完成/受阻"。自动化脚本不得自行提升权限或绕过审批。

## 6. Compatibility Matrix（版本兼容性）

`manifest.yaml#compatibility_matrix` 为唯一机器可读矩阵，字段：`skill_version`、`platform_version`、`status`（六态之一）、`evidence`、`notes`。

规则：

1. 未列入矩阵的组合一律 `PENDING`，禁止高风险操作。
2. 平台版本与技能版本独立演进；升级平台不意味着技能已验证。
3. 当前基线：skill 2.2.0 × platform 0.10.0 / 0.10.0.3（平台升级 VERIFIED，证据 `audit/platform-upgrade-0.10.0-20261214.md`；技能运行时在该平台版本上未复测 → PENDING）。历史基线 skill 1.x/2.0/2.1 × platform 0.9.3 见 `audit/platform-audit.md`；其它版本 PENDING。
4. 技能包自身升级：安装采用 `overwrite=true`，升级前必须记录旧 `contentHash` 并保留旧介质以便回滚；历史 tag `skill-v1.0.0` 不得改写。

## 7. Validation Framework（自动化验证）

统一入口：`python3 scripts/validate-skill/validate.py`（全量）；`--quick` 仅做原有结构校验。输出逐项状态：`PASS` / `FAIL` / `BLOCKED` / `NOT_TESTED` / `NOT_APPLICABLE`。

| # | 检查 | 类型 |
|---|---|---|
| 1 | YAML Frontmatter | 静态 |
| 2 | Manifest Schema（含新字段、版本五处一致） | 静态 |
| 3 | Markdown 链接与本地引用完整性 | 静态 |
| 4 | Runbook 必填章节 | 静态 |
| 5 | Shell/Python 静态分析（shellcheck 缺失 → BLOCKED） | 静态 |
| 6 | 敏感信息扫描（IP/凭据路径/密钥形态） | 静态 |
| 7 | 外部 URL 安全检查（https; 内网地址只告警） | 静态 |
| 8 | 安装/升级/卸载测试 | 环境相关 |
| 9 | SHA256 完整性（全包清单） | 静态 + 环境相关 |
| 10 | Windows/Linux 路径兼容 | 静态 |
| 11 | 生产高风险操作拦截（审批门禁标记） | 静态 |
| 12 | Agent 路由/技能触发 | 环境相关（当前 BLOCKED） |
| 13 | 真实场景验收 | 人工/授权环境（NOT_TESTED） |
| 14 | 结构检查与业务验证区分 | 报告约定 |
| 15 | v2 十目录结构完整性 | 静态 |
| 16 | SKILL.md 路由精简（≤90 行、无地址字面量、≥7 模块卡） | 静态 |
| 17 | 产物 Schema 校验（jsonschema 缺失 → BLOCKED） | 静态 |
| 18 | 评测评分器单元测试（合成数据，仅验证逻辑） | 静态 |
| 19 | v2 采集脚本冒烟（discovery/capacity/observability 输出 JSON） | 静态 + 本地执行 |
| 20 | 九故障场景五段式与 NOT_TESTED 标记 | 静态 |
| 21 | 发现报告事实/推测分离 | 静态 |

约定：**静态结构 PASS 不等于业务功能验证 PASS**；环境相关检查无法执行时必须输出 BLOCKED/NOT_TESTED，不得写作 PASS。

## 8. Release Governance（发布治理）

- 版本：Semantic Versioning `MAJOR.MINOR.PATCH`；`VERSION`、`manifest.yaml`、`package.json`、`dist/VERSION`、`dist/manifest.yaml` 五处必须一致。
- 变更记录：`CHANGELOG.md` 按版本倒序，记录新增/修复/破坏性变更与证据。
- 发布说明：`releases/docs/RELEASE_NOTES.md` 列出变更、兼容性、已知限制、安全审计结论、升级与回滚步骤。
- 完整性：`dist/SHA256SUMS` 覆盖全部发布文件；发布前校验并留存输出。
- 历史资产：tag `skill-v1.0.0` 保留 v1.0.0 全部资产，不覆盖、不改写；新版本新建 tag。
- CI：`.github/workflows/test.yml` 执行验证框架；失败不得合并。
- 发布前安全审计：运行敏感信息扫描、高风险操作门禁检查、凭据传递检查；结果写入 Release Notes。
- 回滚：升级失败时恢复上一版本介质并复验 SHA256；已安装技能按 `runbooks/rollback.md` 删除本次私有技能并核对公共技能计数。
