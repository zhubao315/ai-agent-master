# 故障注入场景状态表（v2）

> 详细五段式流程见 `runbooks/fault-scenarios.md` §6。本表只记录状态与证据路径。
> **全部 `NOT_TESTED`**：无授权测试实例、无真实注入执行记录；不得写 PASS。

| ID | 场景 | 状态 | 注入就绪 | 证据路径 | 备注 |
|---|---|---|---|---|---|
| FS-01 | 模型加载失败 | NOT_TESTED | 否（需测试实例） | — | 配置错误 vs 上游不可达需区分 |
| FS-02 | GPU 显存不足 | NOT_TESTED | 否 | — | 估算可执行，真实 OOM 不可在生产试 |
| FS-03 | Agent 工具调用失败 | NOT_TESTED | 否 | — | 404/403 与权限边界需区分 |
| FS-04 | MCP Server 不可达 | NOT_TESTED | 否 | — | admin 403 为已知加固，非端点故障 |
| FS-05 | RAG 检索异常 | NOT_TESTED | 不适用对象 | `references/rag-operations.md` | 现网无向量库，验证"不虚构" |
| FS-06 | 推理延迟突增 | NOT_TESTED | 否 | — | 需测试环境压测，禁止现机新负载 |
| FS-07 | 模型服务不可用 | NOT_TESTED | 否 | — | ready_targets 不可作健康依据 |
| FS-08 | 平台升级失败 | NOT_TESTED | 否 | — | pending 用同一介质跑完 |
| FS-09 | 服务恢复与回滚 | NOT_TESTED | 否 | — | DB 与应用分开验收 |

## 执行后填写规则

1. 只有取得审批、备份、回退点并实际执行的场景才可改为 PASS / FAIL。
2. 环境受阻写 BLOCKED；未执行写 NOT_TESTED；对象不存在写 NOT_APPLICABLE。
3. 证据路径必须指向可复核文件（探针输出、日志摘要、配置快照），不得填"已完成"。
4. 失败场景进入 `runbooks/postmortem.md` 改进闭环。
