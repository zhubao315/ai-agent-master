# Skill Card — Agent Evaluation

- **触发**：任务成功率、工具成功率、幻觉率、完成时间、Token 成本、人工接管率、回归与版本对比。
- **事实源**：`evals/cases.json`（测试集）、`evals/metrics.md`（口径）、`evals/runner.py`（离线评分）、`references/agent-evaluation.md`。
- **输出**：评估矩阵 + 每用例状态（PASS/FAIL/BLOCKED/NOT_TESTED）+ 前后版本对比。
- **证据要求**：需要真实调用产生的结构化结果；当前 `agent_invocation` BLOCKED，所有实测指标 NOT_TESTED。
- **门禁**：真实调用会触发模型与工具成本，须审批；不得输出 token/个人数据。
- **禁止**：不得用合成样例充当真实评测结果；不得在调用受阻时宣称成功率。
