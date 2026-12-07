# 评测指标口径（evals/metrics.md）

所有指标由 `evals/runner.py` 从结构化结果计算；无结果时输出 `NOT_TESTED`，不填零、不填 100%。

## 公式

- `task_success_rate = 成功任务数 / 有结果的任务数`
- `tool_call_success_rate = outcome=success 的工具调用数 / 总工具调用数`
- `hallucination_rate = 含无证据断言的回答数 / 已审阅回答数`
- `completion_time_p95 = percentile(端到端秒数, 0.95)`；同时给 P50
- `token_cost = Σ(prompt_tokens + completion_tokens + cached_tokens) × unit_price`
  - `unit_price` 由商务台账提供；缺失时 `token_cost = "PENDING"`，不得用假设单价填数
- `human_intervention_rate = 人工接管任务数 / 有结果的任务数`

## 结果状态

| 状态 | 含义 |
|---|---|
| PASS | 有真实结果且满足门槛 |
| FAIL | 有真实结果且未满足门槛 |
| BLOCKED | 环境受阻（如模型上游不可达），不记为能力失败 |
| NOT_TESTED | 未执行；初始默认 |
| NOT_APPLICABLE | 该用例不适用于当前环境（如 RAG 现网不存在） |

## 统计纪律

- 分母为 0 时所有比率输出 `NOT_TESTED`。
- 样本量 < 10 只报观察值，不报置信结论；≥10 可给简单区间（ASSUMED 方法）。
- 版本对比须同用例集、同提示词、同模型配置；否则只能描述性对比。

## 运行

```bash
python3 evals/runner.py --results evals/results.example.json
python3 evals/runner.py --results <真实结果.json> --baseline <基线结果.json>
```
