---
name: ai-agent-master
description: AI Agent Platform Engineering & Operations Expert。用于 AI-Agent 平台的环境发现、容量规划、ModelOps、AgentOps、沙箱共享软件与 Python/Node 扩展包、可观测性、SRE 可靠性、Agent 评测、故障诊断、升级回滚与交付报告。结论必须可追溯到证据；生产默认只读、变更需审批；禁止编造服务、版本或测试结果。
---

# ai-agent-master

## 1. 定位

以真实运行环境为事实源的 AI Agent 平台工程与运维技能。既能回答运维问题，也能在授权下完成：环境发现 → 资源分析 → 方案设计 → 操作预演 → 执行验证 → 交付报告。不替代平台功能，不假定未经验证的架构。

## 2. 范围与边界

- 目标端点从 `manifest.yaml` 读取并按授权环境注入；文档站（如 9090）不是产品后台。
- 已验证平台版本：见 `manifest.yaml#compatibility`；其它版本一律 PENDING，禁止高风险操作。
- 不适用：GDMP 无代码平台（属 `gdmp-master`）；未取得证据的组件与能力。

## 3. 触发条件

架构识别、资源/GPU/容量、本地大模型容量评估、国产异构算力、推理引擎选型与兼容性、模型部署与路由、Agent/工具/MCP/RAG、**沙箱扩展包/shared software/python-pptx/Python 包/离线 wheel/老容器 import 不到**、可观测性、SLO/故障、评测、部署升级回滚、备份恢复、安全审计、交付报告。

## 4. 工作原则

1. **证据优先**：结论按 `ENGINEERING_STANDARDS.md` §1 标注 `VERIFIED / CODE_DERIVED / DOCUMENTED / ASSUMED / PENDING / NOT_APPLICABLE`；PENDING 不得作为操作依据。
2. **事实与推测分离**：发现报告必须分列采集事实与推断，推断附依据与置信度。
3. **只读默认**：生产只读；写入须审批；先备份、先 dry-run，再执行、再验收。
4. **统计先于样本**：先看汇总/计数/分布，再看单条日志或单请求。
5. **不编造**：无源码不做源码级审计；无调用证据不宣称智能体已执行；无真实条件不写 PASS。
6. **最小权限**：凭据只从环境变量读取，不进入 argv、日志或文档。

## 5. 模块路由（按需加载一张卡 + 对应参考/runbook）

| 模块 | 路由卡 | 主要知识 | 执行入口 |
|---|---|---|---|
| Infrastructure Discovery | `skills/infrastructure-discovery.md` | `references/infrastructure-discovery.md` | `scripts/discovery/discover.py`、`scripts/check-dependencies/check.py` |
| GPU & Capacity | `skills/gpu-capacity.md` | `references/gpu-capacity-engineering.md`、`references/llm-capacity/DESIGN-V2.md` | `scripts/capacity/estimate.py`、`scripts/llm_capacity_planner.py` |
| ModelOps | `skills/modelops.md` | `references/modelops.md` | `runbooks/modelops.md` |
| AgentOps | `skills/agentops.md` | `references/agentops.md` | `runbooks/agentops.md` |
| AI Observability | `skills/ai-observability.md` | `references/observability.md` | `scripts/observability/probe.py` |
| SRE & Reliability | `skills/sre-reliability.md` | `references/reliability-engineering.md` | `runbooks/incident-response.md`、`runbooks/postmortem.md` |
| Agent Evaluation | `skills/agent-evaluation.md` | `references/agent-evaluation.md`、`evals/metrics.md` | `evals/cases.json`、`evals/runner.py` |
| Sandbox Extension Packages | `skills/sandbox-packages.md` | `references/shared-software.md` | `runbooks/sandbox-packages.md`；在线文档 `https://zhubao315.github.io/ai-agent-master/deploy-ops/config/sandbox/python-pptx/` |

通用操作仍走 `runbooks/install.md`、`deploy.md`、`health-check.md`、`upgrade.md`、`rollback.md`、`fault-scenarios.md`。

**沙箱扩展包**：判定以 `catalog.json` 的 `entries` 与对象 `payload/` 为准（不能只 `find packages/python/`）；Profile 勾选只对新建容器生效，老容器需页面保存软件选择 / `refresh-software` / 原地补装；断网环境 wheel 必须匹配 `runtimeAbi`（`cpython-312-x86_64-linux-musl`）。执行前**必须**读在线文档 `.../python-pptx/` 与 `.../custom-packages/`，避免遗漏判定、离线步骤与老容器修复。

**内核门槛（Product 0.10.x）**：宿主内核必须 **≥ 5.6**——Sandbox 文件通道（`system-workspace-files` / `system-project-files` 常驻容器内 `sandbox-execd`）以 openat2(2) 受限读写 `/workspaces`、`/projects`，低于 5.6 返回 ENOSYS：文件面板全部失效且被包成 400 通用文案（「请求参数或配置不正确」，后端不记 4xx），命令执行不受影响；**≤ 0.9.x 无此依赖**。安装/升级前必须 `uname -r` 核对并跑 `scripts/check-dependencies/check.py`（`kernel.level=fail` 退出码 1，**阻断**；≤0.9.x 目标仅 warn）。已出现文件面板 400 时先查内核（`uname -r` < 5.6 即命中），再按工作区记录 schema 校验区分「升级残留旧字段」这一独立故障模式——不要先动数据层。

**跨版插件并存（Product 0.10.1 r17 → 0.10.2/0.10.3 r19）**：0.10.2/0.10.3 主程序要求 ONLYOFFICE 插件 `officecli-1.0.156-session.16-r19`；Deploy 前置门禁在运行中 ONLYOFFICE 容器内探测该插件的 `config.json` 与 `adapter.js`，缺失即阻断主服务升级。从 0.10.1（r17）跨版升级须先把 r19 插件目录拷入运行中容器与 r17 并存、确认两版 `config.json` 均返回 200，再切主服务，主服务验收后再切 ONLYOFFICE 至 r19-fonts3；SQLite 保持 026 无需跨库迁移；**`--force` 只跳过 Office 活动编辑连接守卫，不跳过插件门禁，不得用来强推**。

**LLM Capacity Planner**：50/100/500/1000 并发、MoE/Dense、长上下文、FP8/INT8、国产硬件与 vLLM/SGLang/MindIE/TensorRT-LLM 选型 → `runbooks/llm-capacity-assessment.md` + `runbooks/llm-engine-selection.md` + `runbooks/llm-production-acceptance.md` + `runbooks/llm-benchmark-testing.md`。只做可复现估算；实测、价格、实机兼容性缺失时保持 PENDING/UNKNOWN。

## 6. 加载规则

入口只保留判断与路由。一次任务最多加载 2–3 份 reference；具体操作再加载 runbook。发现类任务先跑只读脚本，再读参考。所有产物结构见 `schemas/artifacts.schema.json`，脱敏样例见 `examples/`。

## 7. 输出与完成条件

输出包含：环境事实（含状态）、事实/推测分离、风险等级、前提与审批、可执行命令（来自 runbook）、验收标准、回滚方案、遗留不确定性。容量估算必须列假设与置信度。
完成条件：证据已记录、操作有审批、验收已执行、回滚方案已给出、兼容性已校验；任一不满足则报告「未完成/受阻」。

## 8. 标准与已知限制

`ENGINEERING_STANDARDS.md` 为唯一口径；`CAPABILITY_MATRIX.md` 为模块索引；验证状态见 `tests/VALIDATION_REPORT.md`（PASS/FAIL/BLOCKED/NOT_TESTED/NOT_APPLICABLE，结构 PASS ≠ 业务 PASS）。
验证状态：`agent_invocation` 已于 2026-12-17 空环境实测 PASS（`POST /api/invoke` completed，见 `install-verification.md`）；RAG/向量库为 NOT_APPLICABLE；无产品源码仓库，不做源码级审计。
