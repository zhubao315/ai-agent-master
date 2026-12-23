# 能力模块矩阵（ai-agent-master）

> 每个模块按七项设计：适用场景 / 证据要求 / 参考资料 / 标准 Runbook / 风险门禁 / 自动化测试 / 验收条件。
> 证据状态使用 `ENGINEERING_STANDARDS.md` §1 六态；`PENDING` 项不得作为操作依据。本矩阵是模块索引，不复制参考文档正文。

## 1. Platform Discovery（环境自动识别）

- **适用场景**：接手未知实例、升级前版本核对、发现服务/依赖变更。
- **证据要求**：`verified_version` 与 `/api/health`、镜像标签、`installed-state.json` 比对；9090 与 38060/8060 必须区分（VERIFIED）。
- **参考资料**：`references/environment-baseline.md`、`references/platform-architecture.md`、`references/services-and-dependencies.md`、`audit/platform-audit.md`。
- **标准 Runbook**：`runbooks/health-check.md`（§1-§5）。
- **风险门禁**：LOW（只读）；版本不兼容即停止高风险操作；发现新服务先更新 FDE 再行动。
- **自动化测试**：manifest 版本一致性（静态）；端点探测（NOT_TESTED，需授权）。
- **验收条件**：输出端点性质、版本、服务清单、资源基线四项，每项带证据状态；缺一项即受阻。

## 2. Capacity Engineering（GPU / 显存 / CPU / 内存 / 存储 / 网络）

- **适用场景**：新模型/并发评估、扩容阈值、备份空间评估；本地大模型部署、国产算力与推理引擎选型。
- **证据要求**：128 CPU/499GiB/7×RTX4090/`/data` 80% 基线（VERIFIED）；推理并发、量化、KV Cache 策略（PENDING）。
- **参考资料**：`references/resource-assessment.md`、`references/gpu-management.md`、`references/performance-optimization.md`、`audit/resource-baseline.md`、`references/llm-capacity/DESIGN-V2.md`。
- **标准 Runbook**：`runbooks/gpu-diagnosis.md`、`runbooks/performance-tuning.md`、`runbooks/llm-capacity-assessment.md`、`runbooks/llm-engine-selection.md`、`runbooks/llm-production-acceptance.md`、`runbooks/llm-benchmark-testing.md`。
- **风险门禁**：低风险只读采样；不得在此机启动新推理负载做测试（R7）；容量结论必须列前提/假设/置信度。
- **自动化测试**：容量公式与阈值引用一致性（静态）；`tests/capacity` + `tests/capacity-evaluation` 三轮 + regression + red-team；真实压测 NOT_TESTED。
- **验收条件**：给出最小/推荐/生产规格与置信度；缺推理配置时只报基线，不承诺并发或 SLA。

## 3. ModelOps（部署 / 量化 / 推理 / 路由 / 故障切换）

- **适用场景**：模型接入、默认模型切换、网关路由排障、生图/对话服务异常。
- **证据要求**：模型目录 `/api/admin/models`、网关五个统一名（CODE_DERIVED）；默认 `:18087` 上游存活（PENDING，与文档冲突）；推理框架类型（PENDING）。
- **参考资料**：`references/model-management.md`、`references/inference-operations.md`、`references/gpu-management.md`。
- **标准 Runbook**：`runbooks/model-deploy.md`、`runbooks/gpu-diagnosis.md`。
- **风险门禁**：MEDIUM~HIGH；审批 + 备份 + 测试环境验证；保留旧条目为备用；不凭印象拼路由/target。
- **自动化测试**：模型名与端点引用一致性（静态）；真实调用 BLOCKED（模型上游不可达）。
- **验收条件**：对话/图片真实调用有输出、历史可重读、无 Key 泄露；证据冲突清零前不得宣称链路已切换。

## 4. AgentOps（Runtime / MCP / 工具调用 / RAG / 任务治理）

- **适用场景**：Skillshub 安装、工具调用失败、MCP 配置诊断、RAG 能力问询。
- **证据要求**：SKILL.md 往返实测与安装落点（VERIFIED）；工具/MCP 被事件加固禁用（VERIFIED）；Agent 实际调用（PENDING/BLOCKED）；向量库/RAG（NOT_APPLICABLE）。
- **参考资料**：`references/agent-runtime.md`、`references/rag-operations.md`、`references/security-guide.md`、`audit/skill-runtime-audit.md`。
- **标准 Runbook**：`runbooks/install.md`、`runbooks/incident-response.md`。
- **风险门禁**：安装为 MEDIUM（审批 + API 往返验证 + 公共技能计数基线）；不得依赖 403 的 admin 接口；不得停用加固单元。
- **自动化测试**：frontmatter/结构（静态）；真实调用 BLOCKED；路由触发 NOT_TESTED。
- **验收条件**：上传/读取/删除往返一致、公共技能计数不变、真实调用一次通过；否则报告受阻。

## 5. Observability（Metrics / Logs / Traces）

- **适用场景**：巡检、事件取证、升级前后对照、SLO 数据源。
- **证据要求**：三探针、`status --json`、结构化日志字段与四级 ID（CODE_DERIVED）；Prometheus/OTel 端点（PENDING）。
- **参考资料**：`references/observability.md`、`runbooks/health-check.md`、`runbooks/incident-response.md`。
- **标准 Runbook**：`runbooks/health-check.md`、`runbooks/incident-response.md`。
- **风险门禁**：LOW（只读）；日志外发与字段修改属 MEDIUM+，须审批；凭据不得输出。
- **自动化测试**：日志字段/引用一致性（静态）；探针与链路串联 NOT_TESTED。
- **验收条件**：探针 + 状态快照 + 错误分布 + 一条按 ID 串联链路 + 基线偏差，五项齐全且无凭据外泄。

## 6. Reliability Engineering（SLI / SLO / 错误预算 / 故障演练）

- **适用场景**：量化验收门槛、扩容触发、恢复能力验证。
- **证据要求**：P95/成功率门槛（CODE_DERIVED）；现场 SLI 与 SLA（PENDING）；演练记录（NOT_TESTED）。
- **参考资料**：`references/reliability-engineering.md`、`references/performance-optimization.md`、`references/backup-restore.md`。
- **标准 Runbook**：`runbooks/restart.md`、`runbooks/rollback.md`、`runbooks/upgrade.md`。
- **风险门禁**：演练为 HIGH/MEDIUM，须审批 + 备份 + 窗口；无数据不得声称满足 SLA。
- **自动化测试**：SLI 口径与引用一致性（静态）；真实演练 NOT_TESTED；错误预算脚本 NOT_APPLICABLE。
- **验收条件**：每个 SLI 有口径/数据源/门槛/状态；高风险演练有审批与回退点。

## 7. Lifecycle Governance（部署 / 升级 / 灰度 / 回滚 / 备份恢复）

- **适用场景**：平台升级两步、技能更新、版本升级、失败回滚。
- **证据要求**：升级路径与镜像（CODE_DERIVED）；`installed-state.json#target`（PENDING，现场读取）；原生灰度能力（NOT_APPLICABLE）。
- **参考资料**：`references/lifecycle-governance.md`、`references/upgrade-guide.md`、`references/rollback-guide.md`、`references/backup-restore.md`。
- **标准 Runbook**：`runbooks/upgrade.md`、`runbooks/rollback.md`、`runbooks/install.md`。
- **风险门禁**：HIGH；全量备份 + 测试环境演练 + 两服务分步 + 逐项验收；禁止 `down -v`。
- **自动化测试**：门禁标记与版本五处一致（静态）；真实升级 VERIFIED（`audit/platform-upgrade-0.10.3-20261223.md`、`audit/platform-upgrade-0.10.1.1-20261220.md`、`audit/platform-upgrade-0.10.0-20261214.md`）；真实回滚 NOT_TESTED。
- **验收条件**：每阶段有证据与记录；PENDING 项未被当作通过；未演练项标记 NOT_TESTED。

## 8. Agent Evaluation（任务成功率 / 工具成功率 / 延迟 / 成本 / 接管率）

- **适用场景**：技能真实调用验收、模型/工具变更前后对比。
- **证据要求**：日志字段与 token 用量口径（CODE_DERIVED）；五项指标实测值（PENDING）；`agent_invocation`（BLOCKED）。
- **参考资料**：`references/agent-evaluation.md`、`references/observability.md`、`install-verification.md`。
- **标准 Runbook**：`runbooks/install.md` §6/§9、`runbooks/health-check.md`。
- **风险门禁**：真实调用属变更/成本行为，须审批；不得输出 token/个人数据。
- **自动化测试**：指标口径一致性（静态）；`/api/invoke` BLOCKED；四项统计 NOT_TESTED。
- **验收条件**：五项指标有数据、口径、状态与前后对比；`agent_invocation` 升级为 VERIFIED 后方可宣称真实任务完成。

---

## v2.0 新增模块索引

| 模块 | 适用场景 | 证据要求 | 参考 | Runbook / 脚本 | 风险门禁 | 自动化测试 | 验收条件 |
|---|---|---|---|---|---|---|---|
| Infrastructure Discovery | 接手未知环境、升级前 | OS/CPU/内存/磁盘/网络/容器/GPU/模型/API/Runtime/MCP/DB/缓存/MQ/外部连通性；事实与推测分离 | `references/infrastructure-discovery.md` | `scripts/discovery/discover.py` | 只读；端点探测需审批 | 冒烟 JSON + 报告三段检查（#15/#19/#21） | facts/inferences/gaps 齐全且状态如实 |
| GPU & Capacity | 装载/并发/上下文/扩容、本地大模型、国产算力、引擎选型 | 参数量、bits、layers、kv_heads、head_dim、context、concurrency、显存 | `references/gpu-capacity-engineering.md`、`references/llm-capacity/` | `scripts/capacity/estimate.py`、`scripts/llm_capacity_planner.py`、`examples/capacity-report.md` | R7 禁止现机新负载 | `tests/capacity` + `tests/capacity-evaluation` + regression + red-team；真实压测 NOT_TESTED | W/KV/Free/N_max + 三档 + 假设 + 置信度；不虚构 Benchmark/价格/兼容性 |
| ModelOps | 部署/量化/引擎/健康/路由/切换/版本/基准 | 模型目录、网关、后端、显存；上游存活实测 | `references/modelops.md` | `runbooks/modelops.md` | MEDIUM~HIGH，审批+备份 | 章节检查 + 引用检查（#3/#4） | 真实调用与基准通过；旧配置可回退 |
| AgentOps | Runtime/工具/MCP/RAG/Memory/多 Agent/任务/权限/评测 | Skillshub 往返 VERIFIED；调用 BLOCKED；RAG NOT_APPLICABLE | `references/agentops.md` | `runbooks/agentops.md` | 安装 MEDIUM；绕过权限禁止 | 章节检查 + 场景表（#4/#20） | 安装读回一致；无虚构能力 |
| AI Observability | 巡检/取证/SLO 数据源/成本 | 三探针、日志四级 ID、usage；OTel/Prom/Grafana 先探测 | `references/observability.md` | `scripts/observability/probe.py`、`examples/observability-architecture.md` | 日志外发/新端口需审批 | 探测脚本冒烟（#19） | 信号清单 + 缺口 PENDING；不画已部署图 |
| SRE & Reliability | SLO/错误预算/MTTR/分级/事件/复盘/演练 | SLI 口径来自文档；现场数据与演练记录 PENDING | `references/reliability-engineering.md` | `runbooks/incident-response.md`、`postmortem.md`、`fault-scenarios.md` | 演练 HIGH，审批+备份 | 九场景检查（#20） | 有证据与改进项；无数据不写达标 |
| Agent Evaluation | 成功率/工具成功率/幻觉/时延/成本/接管/回归 | 真实结构化结果；当前全部 NOT_TESTED | `references/agent-evaluation.md`、`evals/metrics.md` | `evals/cases.json`、`evals/runner.py` | 真实调用需审批 | 评分器单测（#18） | 真实结果到位后才计算；合成数据仅验逻辑 |
