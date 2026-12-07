# Agent 评测体系（v2）

> **证据状态**：`CODE_DERIVED`（日志字段、usage 统计口径）｜`PENDING`（真实调用结果与验收集执行）｜`NOT_TESTED`（全部指标当前无实测数据）。
> 纪律：合成样例只用于校验评分器，不得当作真实评测结果；`agent_invocation` 仍 BLOCKED。

## 1 指标定义

| 指标 | 公式 | 数据源 | 当前状态 |
|---|---|---|---|
| Task Success Rate | 达成目标的任务数 / 总任务数 | 验收集判定规则 + 会话结果 | NOT_TESTED |
| Tool Call Success Rate | `outcome=success` 工具调用数 / 总调用数 | 结构化日志 `event/outcome` | NOT_TESTED |
| Hallucination Rate | 含无证据断言的回答数 / 总回答数 | 人工/规则审阅 + 引用证据 | NOT_TESTED |
| Task Completion Time | 端到端秒数（P50/P95） | `durationMs`、四级 ID | NOT_TESTED |
| Token Cost | Σ(prompt+completion+cached tokens) × 单价 | GPUStack usage；单价来自商务台账（PENDING） | NOT_TESTED |
| Human Intervention Rate | 需人工接管的任务数 / 总任务数 | 需先定义"接管"事件 | NOT_TESTED |

辅助：TTFT、TPOT、重试次数、工具调用步数、`MAX_AGENT_STEPS=512` 触顶率。

## 2 评测流程

1. **基准测试**：固定验收集与提示词，记录模型/工具/技能版本与环境基线；每次变更前后各跑一轮。
2. **回归测试**：版本对比时同一用例集必须可重放；差异需附统计口径与置信度。
3. **结果记录**：每用例写 `evals/results*.json`（`status` 用五态；未执行写 NOT_TESTED）。
4. **评分**：`python3 evals/runner.py --results <file>`；离线、确定性、无网络。
5. **验收**：只有 PASS/FAIL 的真实结果才进入发布说明；BLOCKED/NOT_TESTED 不得写"通过"。

## 3 版本对比

- 对比维度：任务成功率、工具成功率、幻觉率、P95 完成时间、单任务 token 成本、人工接管率。
- 判定：任一核心指标下降且超出预设容差（ASSUMED，需 owner 确认）→ 触发回归调查，不得自动发布。
- 样本量与置信区间必须记录；小样本只报观察值，不报统计结论。

## 4 风险门禁

- 评测触发真实模型/工具调用与成本：须审批；不得输出 Token/个人数据。
- 在模型上游不可达时保持 BLOCKED，不把 400 记为 FAIL（环境受阻 ≠ 能力失败）。
- 不得用合成结果充当真实数据；`evals/cases.json` 中所有用例状态初始为 NOT_TESTED。

## 5 与工程标准衔接

- 评测结果进入证据账本（`manifest.yaml#evidence_ledger`）；指标口径经 CI 静态检查。
- 结构检查 PASS 不等于评测通过；场景测试缺口进入可靠性改进闭环（`references/reliability-engineering.md`）。
