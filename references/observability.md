# AI 可观测性体系（v2）

> **证据状态**：`CODE_DERIVED`（三探针、结构化日志字段、四级 ID、usage 统计口径）｜`PENDING`（OTel / Prometheus / Grafana / 指标端点是否部署）｜`NOT_APPLICABLE`（声称平台已内建 APM/Trace 系统）。
> 纪律：**先探测、后接入、再画图**；不得假设工具已安装。生产只读，日志外发/新端口属变更。

## 1 分层模型

| 层 | 已有信号（CODE_DERIVED） | 需探测的组件（PENDING） |
|---|---|---|
| Metrics | `/api/health` 30s 探针；`ai-agent-deploy status --json` 的 phase/pending/sandboxError；`nvidia-smi`/`docker stats`/`df` | Prometheus 端点、exporter、OTel Collector |
| Logs | stdout 单行 JSON：`ts/level/component/event/outcome`、`requestId/invocationId/sessionId/turnId`、`durationMs` | 集中日志（Loki/ELK）、保留期、脱敏规则 |
| Traces | 四级 ID 可手工串联调用链；网关与工具调用 `outcome` | OpenTelemetry SDK/Collector、Jaeger/Tempo、span 命名 |
| 模型请求 | `/api/invoke` 入口、模型路由、usage 表（请求数/prompt/completion/缓存 token） | 请求级 token 成本标签、按模型/路由/用户维度报表 |
| Agent 工具 | 工具 ZIP 与 Workspace 调用、`loadTools` 渐进发现 | 工具 span/事件规范、成功率按工具聚合 |

## 2 探测先行（`scripts/observability/probe.py`）

按顺序探测并记录 `PASS / FAIL / BLOCKED / NOT_APPLICABLE`：

1. 本地端口（如 9090/9100/4317/4318/3000）是否有监听（`ss -ltn`）。
2. 已知路径是否存在（如 Prometheus `/-/ready`、Grafana `/api/health`、OTel `/healthz`）——仅在显式设置目标时探测。
3. 进程/容器名关键字（prometheus/grafana/otel/loki/jaeger/tempo）。
4. 日志格式是否含四级 ID 与 `durationMs`（需样本，默认 NOT_TESTED）。

探测失败只能记 BLOCKED；不得生成"已部署"的架构图。

## 3 关联键与错误分类

- 关联键优先级：`requestId`（响应头 `X-Request-Id`）→ `invocationId` → `sessionId` → `turnId`。
- 错误分类维度：层级（平台/模型/Sandbox/文档/跨机依赖）、类型（配置/网络/权限/容量/上游）、可恢复性（自动/人工/不可恢复）。
- 异常关联：先按 `level/component/event/outcome` 汇总分布，再取单条链路；禁止先取样后下结论。

## 4 Token 成本统计

- GPUStack `/v2/usage/summary`、`POST /v2/usage/breakdown`、`/v2/dashboard/usage`、表 `model_usages`（CODE_DERIVED）。
- 维度：模型路由 / Provider / 模型 / 用户 / API Key / 日期；只记用量不记请求内容。
- 成本 = token 用量 × 单价（单价来自商务台账，PENDING）；不得凭印象填单价。

## 5 接入流程（须审批）

1. 运行探测脚本，产出信号清单与缺口。
2. 与 SLI/SLO 对齐：只采集能支撑 SLI 的信号（见 `references/reliability-engineering.md`）。
3. 在测试环境验证 OTel span/指标命名与日志脱敏，再申请生产接入。
4. 更新 `examples/observability-architecture.md` 与 FDE；未探测到的组件保留虚线与 PENDING。

## 6 风险门禁与验收

- 日志/dump 可能含个人数据：外发前脱敏，留存位置受控。
- 禁止输出 Token、密码、License 私钥；禁止开放未审批端口。
- 验收条件：探测清单完整、信号有 owner 与状态、关联键可用、缺口标 PENDING；结构检查 PASS 不等于监控已上线。
