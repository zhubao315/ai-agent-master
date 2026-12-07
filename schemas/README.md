# Schemas（机器可读契约）

`artifacts.schema.json` 使用 JSON Schema draft 2020-12，定义 v2.0 产物的最小结构：

| `$defs` 键 | 用途 | 消费方 |
|---|---|---|
| `evidenceLedgerEntry` | 证据账本条目 | `manifest.yaml#evidence_ledger`、`ENGINEERING_STANDARDS.md` |
| `discoveryReport` | 基础设施发现报告（事实/推测分离） | `scripts/discovery/discover.py`、`examples/discovery-report.md` |
| `capacityEstimate` | GPU/模型容量估算 | `scripts/capacity/estimate.py`、`examples/capacity-report.md` |
| `evalCase` / `evalResult` | Agent 评测用例与结果 | `evals/cases.json`、`evals/runner.py` |
| `scenarioResult` | 9 个故障场景的五段式结果 | `runbooks/fault-scenarios.md`、`tests/scenarios/fault-injection-cases.md` |
| `incidentRecord` | 事件记录与复盘 | `runbooks/postmortem.md` |

## 校验

```bash
python3 scripts/schemas/validate_artifacts.py      # 校验本仓库示例产物
```

- 已安装 `jsonschema` → 输出 PASS/FAIL。
- 未安装 → 输出 BLOCKED，不伪造 PASS。
- 所有 `status` 字段使用六态证据状态或五态结果状态，不得混用。
- 报告中的地址、凭据、拓扑一律占位；schema 不允许私密字段成为必填项。
