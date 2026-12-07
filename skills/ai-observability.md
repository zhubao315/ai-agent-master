# Skill Card — AI Observability

- **触发**：巡检、事件取证、SLO 数据源、模型/工具调用追踪、Token 成本统计。
- **事实源**：`scripts/observability/probe.py`（先探测）、`references/observability.md`、`examples/observability-architecture.md`。
- **输出**：已存在信号清单（Metrics/Logs/Traces/OTel/Prometheus/Grafana）+ 缺失项 PENDING + 关联键（requestId/invocationId/sessionId/turnId）。
- **证据要求**：三探针、结构化日志字段、usage 统计口径来自随包文档；OTel/Prometheus/Grafana 是否部署必须探测，不得假设。
- **门禁**：日志外发/新端口接入属变更，须审批；禁止输出凭据与个人数据。
- **禁止**：不得画"已部署"的监控架构图；探测失败只能记 BLOCKED。
