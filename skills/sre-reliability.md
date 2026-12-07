# Skill Card — SRE & Reliability

- **触发**：SLI/SLO、错误预算、MTTR、故障分级、事件响应、复盘、容灾演练、备份恢复验证。
- **事实源**：`references/reliability-engineering.md`、`runbooks/incident-response.md`、`runbooks/postmortem.md`、`runbooks/fault-scenarios.md`。
- **输出**：量化门槛（口径+数据源+状态）、事件等级与 MTTR、复盘与改进项、演练记录。
- **证据要求**：P95/成功率门槛来自随包文档（CODE_DERIVED）；现场 SLI 与 SLA（PENDING）；演练记录（NOT_TESTED）。
- **门禁**：演练/恢复为 HIGH/MEDIUM，须审批+备份+窗口；无数据不得声称满足 SLA。
- **禁止**：不得把静态检查 PASS 写成可靠性验证 PASS；不得虚构演练结果。
