# Release Notes — ai-agent-master 2.0.0

- 日期：2026-12-07
- 版本类型：MAJOR（工程结构升级；不新增产品能力声明）
- 历史资产：`skill-v1.0.0`、`skill-v1.1.0` 标签与 `releases/v1.0.0/`、`releases/v1.1.0/` 归档保持不变。

## 变更摘要

1. SKILL.md 收敛为 57 行路由入口；新增 `skills/` 七张模块卡，技术知识按需加载。
2. 新增七个专业模块：Infrastructure Discovery、GPU & AI Capacity Engineering、ModelOps、AgentOps、AI Observability、SRE & Reliability、Agent Evaluation。
3. 新增 `schemas/`、`examples/`、`evals/` 与三只只读采集器（discovery / capacity / observability probe），输出事实与推测分离。
4. 新增 ModelOps / AgentOps / 九场景故障 / 复盘四份 runbook；九场景全部 `NOT_TESTED`。
5. 验证框架由 14 项扩展至 21 项；CI 增加 schema、评测、采集器冒烟与场景完整性门禁。

## 交付物

见 `RELEASE_PLAN_v2.md` §2 清单；架构发现、容量评估、ModelOps/AgentOps 手册、可观测性架构、SRE 治理、评测测试集、故障 runbook、自动化测试、发布计划均已落盘。

## 兼容性

| 技能版本 | 平台版本 | 状态 | 说明 |
|---|---|---|---|
| 1.0.0 / 1.1.0 | 0.9.3 | VERIFIED | 历史基线，见旧 Release Notes |
| 2.0.0 | 0.9.3 | VERIFIED | 同一运行基线；仅工程与知识结构变化 |
| 任一 | 其它版本 | PENDING | 禁止高风险操作 |

## 验证结果（详见 `tests/VALIDATION_REPORT.md`）

- 21 项检查：结构/schema/评测逻辑/采集脚本/九场景完整性全部 PASS；FAIL=0。
- BLOCKED：shellcheck 未安装、历史拓扑人工复核、明文 http 引用复核、Skillshub API 需凭据、`agent_invocation`。
- NOT_TESTED：Windows 执行、真实场景验收。
- 九故障场景与全部评测指标均为 NOT_TESTED；合成数据仅验证评分逻辑，不代表真实评测。

## 安全审计

| 项 | 状态 | 结论 |
|---|---|---|
| 凭据传递 | PASS | 仅环境变量，不进入 argv/日志/文档 |
| TLS | PASS | 默认校验证书，显式开关才降级 |
| 脚本静态 | BLOCKED | shellcheck 缺失；py_compile/bash -n/node --check 通过 |
| 敏感信息 | BLOCKED | 无凭据字面量；历史 IP/路径需人工复核 |
| 生产只读默认 | PASS | manifest 约束 + runbook 门禁 |
| 高风险拦截 | PASS | 含破坏性命令文件均带审批/备份/dry-run 标记 |
| 未执行生产操作 | PASS | 无重启、迁移、发布、注入或凭据采集 |

> 新增文件未写入内部 IP / Token / 生产拓扑；既有历史证据保留并在审计中登记为待复核。

## 升级与回滚

- 升级：`npm install -g github:zhubao315/ai-agent-master#skill-v2.0.0`；安装前记录旧 `contentHash`。
- 验证：`deploy/verify-install.sh`、`python3 scripts/validate-skill/validate.py`、`sha256sum -c SHA256SUMS`。
- 回滚：删除本次私有技能或恢复 `skill-v1.1.0` 资产；不改写历史 tag。
- 远端发布与 GitHub Release 需 owner 审批执行（本工作未推送）。

## 已知限制（不得宣称已验证）

- `agent_invocation` BLOCKED；真实任务成功率等指标 NOT_TESTED。
- 九故障场景未执行；无授权测试实例。
- RAG/向量库 NOT_APPLICABLE；无产品后端源码，不做源码级审计。
