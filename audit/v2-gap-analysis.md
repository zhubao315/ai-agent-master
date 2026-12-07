# v2.0 差距分析（Stage 0，2026-12-07）

> 基线：分支 `engineering-upgrade` HEAD `07b0fea`（skill v1.1.0）。方法：读取当前 74 个 tracked 文件与 v1.1.0 交付报告，逐项对照 v2.0 任务书。只读，未修改任何文件。
> 证据状态沿用 `ENGINEERING_STANDARDS.md` §1 六态。

## 1. 七模块覆盖度

| v2.0 模块 | v1.1.0 现状 | 差距 | 等级 |
|---|---|---|---|
| Infrastructure Discovery | `references/environment-baseline.md`、`services-and-dependencies.md` 含实测事实；无自动发现脚本、无事实/推测分离输出 | 缺统一发现脚本、结构化报告、OS/网络/K8s/MCP/MQ/外部连通性探测 | 高 |
| GPU & AI Capacity Engineering | `resource-assessment.md`、`gpu-management.md` 有基线与经验阈值 | 缺参数量→权重显存、KV Cache、并发/上下文、TTFT/TPOT、多模型竞争、安全余量的显式计算与置信度 | 高 |
| ModelOps | `model-management.md`、`inference-operations.md`、`runbooks/model-deploy.md` 覆盖接入/路由/排障 | 缺量化、推理引擎配置、故障切换、版本管理、性能基准的独立手册 | 中高 |
| AgentOps | `agent-runtime.md`、`rag-operations.md` 覆盖 Skillshub/MCP/RAG 边界 | 缺生命周期、工具注册、Memory、多 Agent、任务状态、权限安全、质量评估的体系化手册 | 高 |
| AI Observability | `observability.md` 定義日志/探针/ID，明确 OTel 端点 PENDING | 缺"先探测再接入"的 OTel/Prometheus/Grafana 探测脚本与架构样例、模型/工具追踪、Token 成本关联 | 高 |
| SRE & Reliability | `reliability-engineering.md` 有 SLI/SLO/演练表 | 缺错误预算运算、MTTR、故障分级、事件管理、复盘、容灾演练、备份恢复验证闭环 | 中高 |
| Agent Evaluation | `agent-evaluation.md` 定义五项指标，全部 PENDING/BLOCKED | 缺 hallucination rate、回归测试、版本对比、可执行测试集与离线评分器 | 高 |

## 2. 工程结构差距

| 目录 | v1.1.0 | v2.0 要求 |
|---|---|---|
| `skills/` | 无 | 需模块路由卡，保持 SKILL.md 精简 |
| `schemas/` | 无 | 需证据/发现/容量/评测/场景/事件的机器可读契约 |
| `examples/` | 无 | 需脱敏样例报告与架构图 |
| `evals/` | 无 | 需测试集、指标口径、离线评分器 |
| `audit/`、`references/`、`runbooks/`、`scripts/`、`tests/`、`deploy/` | 已有 | 需按模块补齐，不删既有有效知识 |

- `SKILL.md` 当前 75 行，含大段描述与具体端点；应收敛为路由入口，技术知识按需加载。

## 3. 验收场景差距

- `tests/scenarios/cases.md` 有 14 条"待执行"用例，但未覆盖 v2.0 要求的 9 个故障场景，且无"故障注入/可控模拟 → 预期检测 → 诊断 → 恢复 → 验收证据"五段式结构。
- 必须逐场景标记 `NOT_TESTED`（无授权环境），不得写模拟通过。

## 4. 交付物差距

v1.1.0 已有审计报告、CI、发布说明；缺：架构发现报告、容量评估报告、ModelOps/AgentOps 手册、可观测性架构、SRE 治理体系、Agent 评测测试集、9 场景故障 runbook、v2.0 发布计划。

## 5. 约束与风险

- 无产品源码仓库、无生产授权、无凭据 → 所有真实调用/故障注入均 `BLOCKED` 或 `NOT_TESTED`。
- 不得新增内部 IP/Token 到公开文档；样例一律用占位符与假设值。
- 不得删改 v1.0.0/v1.1.0 tag 资产；新增 `releases/v1.1.0/` 归档。
- 保持与 gdmp-master 的职责边界；GDMP 无 Skill Runtime 事实不进入本包。

## 6. 执行计划（小步提交）

1. 结构 + schemas + SKILL.md 路由化 + manifest v2 字段
2. Infrastructure Discovery（参考 + 脚本 + 样例报告）
3. GPU/Capacity（参考 + 计算器 + 样例报告）
4. ModelOps + AgentOps（参考 + runbook）
5. Observability + SRE 深化（参考 + 探测脚本 + 复盘 runbook + 架构样例）
6. Evals + 9 场景故障库 + 测试
7. 验证框架扩展 + CI
8. v2.0.0 发布（版本/CHANGELOG/Release Notes/发布计划/校验和/tag）
