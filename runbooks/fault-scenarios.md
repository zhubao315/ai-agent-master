# 标准故障诊断 Runbook（9 个可控场景）

> 证据：`references/agentops.md`、`references/modelops.md`、`references/gpu-capacity-engineering.md`、`references/rag-operations.md`、`runbooks/incident-response.md`。
> **状态纪律**：全部场景 `NOT_TESTED`。无授权环境、无真实故障注入执行记录，不得写 PASS；合成/占位命令只用于预演设计。
> 所有注入仅在授权测试实例进行，须审批 + 备份 + 回退点；禁止在生产注入故障。

## 1 适用版本

- Product 0.10.0 / 0.10.0.3（见 `manifest.yaml#compatibility`）；场景适用于该版本的平台/模型/Sandbox 边界。
- 不适用：未取得证据的其它平台版本；GDMP 平台（属 `gdmp-master`）。

## 2 操作环境

- 目标：授权测试实例（与生产隔离）；资源基线见 `references/environment-baseline.md`。
- 工具：`ai-agent-deploy status --json`、三探针、四级 ID、`nvidia-smi`、`docker logs`、容量估算器。
- 事件加固单元保持 active；不得停用或绕过。

## 3 风险等级

- **HIGH**：升级失败、模型服务不可用、回滚/恢复演练（须审批 + 窗口 + 备份 + 回退点）。
- **MEDIUM**：工具/MCP/路由模拟（须审批 + dry-run）。
- **LOW**：只读检测与日志取证。
- 禁止在现机新增推理负载做压测（R7）。

## 4 前置条件

- 每个场景有：审批单、测试实例、备份与回退点、观测基线、执行人与复核人。
- 故障注入方式必须可控、可撤销；不得使用破坏性未知命令。
- 场景结果写入 `tests/scenarios/fault-injection-cases.md` 与证据账本。

## 5 需要检查的信息

- 基线：三探针结果、`status --json` 的 phase/pending/sandboxError、资源水位、错误率分布、四级 ID。
- 变更记录：注入窗口内的模型/工具/配置变更；加固单元状态。
- 每场景的预期检测信号与验收证据（见 §6）。

## 6 具体操作（9 场景，全部 NOT_TESTED）

| # | 场景 | 故障注入 / 可控模拟（测试实例） | 预期检测结果 | 诊断过程 | 恢复方法 | 验收证据 |
|---|---|---|---|---|---|---|
| FS-01 | 模型加载失败 | 用不存在的 modelId 或错误 baseUrl 在测试环境保存模型条目 | 保存/测试模型失败；`/api/health` 默认模型异常；日志含模型错误码 | 核对 modelId/baseUrl/上下文/Token 归属；区分配置错误与上游不可达 | 恢复备份的模型配置；保留旧条目为备用 | 配置前后快照、测试模型请求输出、探针恢复记录 |
| FS-02 | GPU 显存不足 | 以超长上下文+高并发参数运行容量估算器；测试实例加载超规格模型 | `N_max < 1` 或 OOM；`nvidia-smi` 显存接近上限 | 对比 W/KV/Free 估算与实测；确认量化/KV 策略是否生效 | 缩上下文/改量化/减并发/切回旧权重；不得清显存盲重启 | 估算输出 + nvidia-smi 前后对比 + 回退记录 |
| FS-03 | Agent 工具调用失败 | 在测试工作空间禁用某工具或配置不可达工具端点 | 工具 `outcome!=success`；任务失败或重试 | 按四级 ID 串联日志；区分权限/网络/配置/被禁用接口 (403) | 恢复工具配置或改用备用工具；不绕过权限 | 工具调用日志片段（脱敏）+ 任务恢复证据 |
| FS-04 | MCP Server 不可达 | 配置测试 MCP 端点为不可达地址，观察原生 MCP 配置路径 | MCP 调用超时/连接拒绝；admin MCP 设置可能 403 | 区分事件加固 403 与端点不可达；核对 streamable-http/stdio 配置 | 恢复可用端点；保留配置备份；不反复重试保存 | 端点探测结果、错误分类、恢复后调用记录 |
| FS-05 | RAG 检索异常 | 提出需向量检索的问题，验证不虚构向量库/索引 | 回答应标 RAG `NOT_APPLICABLE`；无向量库命令出现 | 核对运行清单与 `references/rag-operations.md`；确认无 Embedding/Rerank | 无需恢复（对象不存在）；若真出现 RAG 服务，先更新证据 | 回答记录 + 运行清单引用；无虚构配置 |
| FS-06 | 推理延迟突增 | 测试实例阶梯并发 + 长上下文，观察 TTFT/P95 变化 | TTFT/P95 超 SLO 80%；`durationMs` 分布右移 | 先统计后样本；查 GPU 利用率、队列、上下文长度、同机负载 | 限流/排队/缩上下文/降级模型；不得在现机新增负载 | 压测曲线、SLI 对照、恢复后复测 |
| FS-07 | 模型服务不可用 | 在测试环境停止/隔离模型后端，观察网关行为 | `/v1/models` 缺名或 503；`ready_targets` 不可靠 | 逐层探网关→后端→显存；核对路由 target 全量列表 | 切直连备选/恢复后端；按备份恢复路由 | 探针记录、路由备份、恢复后真实调用 |
| FS-08 | 平台升级失败 | 测试实例模拟升级中断/pending，或参数集不完整 | `status --json` 出现 pending；服务不健康 | 核对 `installed-state.json#target` 的 compose/env 顺序与介质校验 | 用同一介质跑完 pending；或两服务各自单独回退 | 升级/回退日志、备份 manifest、验收清单 |
| FS-09 | 服务恢复与回滚 | 在完成 FS-01~08 后执行恢复演练（无业务写入实例） | 三探针恢复；`phase=installed`；业务冒烟通过 | 对照基线逐项核对项目/配置/模型/Workspace/字体 | 按 `runbooks/rollback.md` 与备份通道恢复；DB 与应用分开 | RTO 记录、恢复后探针/冒烟证据、改进项 |

> 每个场景的状态均为 `NOT_TESTED`。执行后把状态改为 PASS/FAIL/BLOCKED 并附证据，不得批量标通过。

## 7 实际命令（模板，占位符来自授权台账）

```bash
# 通用取证（注入前后各一次）
DOCKER_CONTEXT=default ai-agent-deploy status --config "$INSTANCE_CONFIG" --json
curl -kfsS <产品端点>/api/health
nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader
python3 scripts/capacity/estimate.py --params-b <B> --context <N> --concurrency <N>
# 故障注入命令须在测试环境按审批方案编写；本 runbook 不提供可直接执行的破坏性命令
```

## 8 预期结果

- 每个场景的"预期检测结果"与实际观测一致；不一致需记录为诊断缺口。
- 无场景在生产执行；加固单元保持 active；无凭据/个人数据外泄。

## 9 验收标准

- [ ] 九场景均有证据文件，状态如实（当前全部 NOT_TESTED）。
- [ ] 每个场景含注入/检测/诊断/恢复/证据五段。
- [ ] 恢复后复跑 `runbooks/health-check.md` 全部探针与业务冒烟。

## 10 失败处理

| 现象 | 处置 |
|---|---|
| 注入无法撤销 | 立即停止，按回退点恢复；上报 owner |
| 探测命令无权限 | 标 BLOCKED，申请授权，不伪造结果 |
| 场景结果不可用 | 标 NOT_TESTED，列入可靠性改进闭环 |
| 误在生产执行 | 立即停止并按事件流程上报（本 runbook 禁止此情形） |

## 11 回滚步骤

- 按各场景"恢复方法"执行；统一遵循 DB 与应用回滚分离、镜像回退不等于数据回退。
- 回滚后重新执行健康检查和评测回归。

## 12 操作记录

| 时间 | 场景 ID | 审批人 | 注入方式 | 检测结果 | 诊断结论 | 恢复动作 | 验收证据 | 状态 |
|---|---|---|---|---|---|---|---|---|
| | | | | | | | | NOT_TESTED |
