# Skill Card — ModelOps

- **触发**：模型部署/加载失败、量化、推理引擎配置、健康检查、路由、故障切换、版本管理、基准测试。
- **事实源**：`references/modelops.md`、`runbooks/modelops.md`、`references/model-management.md`、`references/inference-operations.md`。
- **输出**：变更方案（含审批/备份/dry-run/回滚）、健康检查证据、基准对比、版本台账。
- **证据要求**：模型目录 `/api/admin/models`、网关路由、后端健康、GPU 显存；默认模型上游存活状态必须实测（当前 PENDING）。
- **门禁**：模型配置为 MEDIUM~HIGH 变更；保留旧条目为备用；不得凭印象拼 target/路由。
- **禁止**：不得输出 API Key；不得宣称推理框架类型（无源码/启动参数证据）。
