# 示例：可观测性架构（探测驱动，非已部署声明）

> 本图是**目标架构草案**。实线 = 已有证据的信号（CODE_DERIVED）；虚线 = 需探测后确认的组件（PENDING）。
> 未运行 `scripts/observability/probe.py` 之前，不得把虚线画成实线。

```
[产品实例 /api/health, status --json] ──事实──> [巡检 & SLI 输入]
[结构化日志 ts/level/component/event/outcome] ──事实──> [按 level/component 汇总]
        └── 四级 ID: requestId → invocationId → sessionId → turnId ──> [单链路串联]
[GPUStack usage / model_usages] ──事实──> [token 用量 → 成本统计（单价 PENDING）]
                    │
                    ··· (PENDING) OpenTelemetry SDK / Collector ···> [Traces backend]
                    ··· (PENDING) Prometheus + exporter ············> [Metrics TSDB]
                    ··· (PENDING) Loki/ELK ························> [日志集中]
                    ··· (PENDING) Grafana ·························> [看板/告警]
```

## 探测结果模板（由 probe.py 填充）

| 组件 | 容器/端口线索 | 状态 | 后续动作 |
|---|---|---|---|
| Prometheus | 未探测 | NOT_APPLICABLE | 先 `probe.py`；确认后再接入 |
| Grafana | 未探测 | NOT_APPLICABLE | 同上 |
| OTel Collector | 未探测 | NOT_APPLICABLE | 同上 |
| 日志集中 | 未探测 | NOT_APPLICABLE | 需日志样本验证脱敏 |
| HTTP 探针 | 默认禁用 | NOT_APPLICABLE | 审批后设置目标 |

## 接入顺序（须审批）

1. 只读探测 → 2. 对齐 SLI → 3. 测试环境验证 span/metric 命名与脱敏 → 4. 生产接入 → 5. 更新 FDE 与本图。

## 禁止

- 不得虚构 exporter 名称、端点、仪表盘 UID 或告警规则。
- 不得把日志样本中的 requestId/Token 写入公开文档或外部系统。
- 结构检查 PASS 不等于监控已上线；组件未探测到只能写 BLOCKED / NOT_APPLICABLE。
