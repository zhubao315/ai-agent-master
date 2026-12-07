# Skill Card — AgentOps

- **触发**：Agent 生命周期、工具注册/调用、MCP、RAG 检索、Memory、多 Agent 协作、任务状态、权限安全、质量评估。
- **事实源**：`references/agentops.md`、`runbooks/agentops.md`、`references/agent-runtime.md`、`references/rag-operations.md`。
- **输出**：调用链诊断（四级 ID）、工具/MCP 配置边界、RAG 适用性结论、评测口径。
- **证据要求**：Skillshub 安装往返 VERIFIED；MCP/工具 admin 接口 403（事件加固）VERIFIED；实际会话调用 BLOCKED；向量库/RAG NOT_APPLICABLE。
- **门禁**：安装/删除私有技能须审批 + 备份 contentHash + 测试环境往返；不得依赖被禁用接口。
- **禁止**：不得把文件/知识工具写成向量 RAG；不得宣称智能体已按技能完成真实任务。
