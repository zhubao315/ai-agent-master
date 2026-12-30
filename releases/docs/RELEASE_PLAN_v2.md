# v2.0 发布计划

## 1 版本与范围

- 版本：`2.0.0`（MAJOR：目录结构、入口形态和能力模块发生不兼容的组织变化；知识内容不删改）。
- 目标：从"运维问答技能"升级为"AI Agent Platform Engineering & Operations Expert"，具备授权下的发现→分析→设计→预演→验证→交付闭环。
- 边界：不替代平台功能；不新增产品能力声明；GDMP 不纳入本包。

## 2 发布资产清单

| 交付物 | 路径 | 状态 |
|---|---|---|
| AI Agent 平台架构发现报告 | `examples/discovery-report.md` | 完成（脱敏，基于既有证据） |
| GPU 与模型容量评估报告 | `examples/capacity-report.md` | 完成（假设场景，含置信度） |
| ModelOps 操作手册 | `runbooks/modelops.md` | 完成 |
| AgentOps 操作手册 | `runbooks/agentops.md` | 完成 |
| 可观测性架构 | `examples/observability-architecture.md` | 完成（探测驱动，非已部署声明） |
| SRE 可靠性治理体系 | `references/reliability-engineering.md` + `runbooks/postmortem.md` | 完成 |
| Agent Evaluation 测试集 | `evals/cases.json` + `evals/metrics.md` + `evals/runner.py` | 完成（评分器逻辑已测） |
| 标准故障诊断 Runbook | `runbooks/fault-scenarios.md` + `tests/scenarios/fault-injection-cases.md` | 完成（9 场景，全部 NOT_TESTED） |
| 完整自动化测试 | 21 项验证框架 + CI + 评测单测 + schema 校验 | 完成（FAIL=0） |
| v2.0 发布计划 | 本文件 | 完成 |

## 3 发布前门禁（本地已完成）

- [x] 版本五处一致（VERSION / manifest / package.json / dist/VERSION / dist/manifest）。
- [x] dist 与根目录 SKILL.md / manifest.yaml 同步。
- [x] dist/SHA256SUMS 与根级 SHA256SUMS 生成并校验通过。
- [x] 目录结构、路由精简、schema、评测、采集脚本、九场景检查全部通过。
- [x] 历史标签与资产未改写；新增 `releases/v1.1.0/` 归档。

## 4 需 owner 执行的动作（本工作未执行）

1. 审查 `v2.0-upgrade` 分支的逐提交 diff。
2. 合并到 main，推送本地 tag `skill-v2.0.0`。
3. 创建 GitHub Release，附 `dist/SHA256SUMS`、`RELEASE_NOTES.md`、`RELEASE_PLAN_v2.md`。
4. 发布公告中明确：九个场景 NOT_TESTED、`agent_invocation` BLOCKED、无产品源码仓库。

## 5 回滚方案

- 技能版本回滚：使用 `skill-v1.1.0` / `skill-v1.0.0` 标签资产；私有技能按 `runbooks/install.md` §11 删除后重装。
- 不改写历史 tag；不删除 `releases/` 归档。
- 回滚后运行 `deploy/verify-install.sh` 与验证框架复验。

## 6 后续迭代（按优先级）

1. P0：模型上游恢复后复验 `/api/invoke`，把 agent_invocation 升级为 VERIFIED。
2. P0：取得授权测试实例后逐项执行 9 场景，填真实证据；未执行前保持 NOT_TESTED。
3. P1：CI 安装 shellcheck 解除 BLOCKED；增加 Windows runner 解除 NOT_TESTED。
4. P1：历史拓扑/地址人工脱敏复核，发布 v2.1.0（不破坏证据账本）。
5. P2：真实评测结果入库，补 hallucination / intervention 统计与回归基线。
