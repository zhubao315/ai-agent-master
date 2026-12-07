# 可观测性（Metrics / Logs / Traces）

> **证据状态**：`CODE_DERIVED`（结构化日志字段、三条健康探针、调用 ID 来自随包文档与 `runbooks/health-check.md`）｜`PENDING`（平台是否暴露 Prometheus/OTel 端点、指标保留期、告警通道未取得证据）｜`NOT_APPLICABLE`（宣称平台内建 APM/Trace 系统——现无证据）。
> 生产只读。本文件只定义"能从现有证据得到什么"，不虚构监控端点或仪表盘。

## 1 适用场景

- 日常巡检与异常定位：需要按时间/级别/组件汇总日志，再按调用链 ID 串联单条请求。
- 升级、模型切换、沙箱重启前后的对比验收。
- 输出 SLO 数据所需的延迟/错误率原始口径（正式 SLI 见 `references/reliability-engineering.md`）。

## 2 证据要求

| 信号 | 已知来源（CODE_DERIVED） | 状态 |
|---|---|---|
| 健康信号 | `/api/health`（每 30s、失败重试 3 次【合同】）、`/health`（Quse）、`/healthcheck`（ONLYOFFICE） | CODE_DERIVED |
| 部署状态 | `ai-agent-deploy status --config "$INSTANCE_CONFIG" --json`（phase / pending / sandboxError） | CODE_DERIVED |
| 结构化日志 | stdout 单行 JSON：`ts/level/component/event/outcome`、`requestId/invocationId/sessionId/turnId`、`durationMs` | CODE_DERIVED |
| 资源信号 | `nvidia-smi`、`docker stats`、`free -h`、`df -h /data` | VERIFIED（采集命令） |
| 用量信号 | GPUStack `/v2/usage/summary`、`/v2/usage/breakdown`、`model_usages` 表（记录请求数/token，不记内容） | CODE_DERIVED |
| Metrics/OTel 端点 | 未发现 | PENDING |

## 3 标准操作（对应 `runbooks/health-check.md`、`runbooks/incident-response.md`）

1. **统计先于样本**：先看 `status --json`、三探针、错误计数与分布，再取单条日志。
2. **调用链串联**：从响应头 `X-Request-Id` 取 `requestId`，按 `requestId → invocationId → sessionId → turnId` 逐级 grep；日志只留在受控台账，不外发。
3. **分层定位**：平台侧 / 模型侧 / Sandbox 侧 / 文档侧 / 跨机依赖侧，逐层缩小（见 `runbooks/incident-response.md` §6）。
4. **基线对照**：与 `references/environment-baseline.md` 的 `/data` 水位、GPU 显存、五容器状态对比，偏差需标注。

## 4 风险门禁

- LOW：只读采集与日志汇总，无需变更审批；但日志/转储可能含个人数据，必须脱敏后记录。
- 禁止把 `requestId`/日志内容发送到外部系统；禁止输出 Token、密码、License 私钥。
- 修改日志级别、接入外部监控、开启新端口属于 MEDIUM/HIGH 变更，须审批。

## 5 自动化测试与验收

| 测试 | 状态 | 说明 |
|---|---|---|
| 三探针可用性 | NOT_TESTED（需授权环境） | `runbooks/health-check.md` 提供命令 |
| 结构化日志字段完整性 | NOT_TESTED | 需现场日志样本 |
| Metrics/OTel 端点发现 | PENDING | 发现后再更新本文件与矩阵 |
| 静态：日志字段与 runbook 引用一致性 | 由验证框架检查 | 链接与章节检查 |

**验收条件**：能给出"探针结果 + 状态快照 + 错误分布 + 一条按 ID 串联的链路 + 基线偏差"五项证据，且不输出任何凭据；否则报告受阻。
