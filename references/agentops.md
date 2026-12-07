# AgentOps（Agent 运行治理）

> **证据状态**：`VERIFIED`（Skillshub SKILL.md 上传/读回/删除往返、工具/MCP admin 接口 403、工作空间加载）｜`CODE_DERIVED`（调用链、工具 ZIP、渐进加载、会话快照）｜`PENDING`（真实会话调用、Memory 策略、多 Agent 编排）｜`NOT_APPLICABLE`（向量 RAG、源码级 Runtime 走读）。
> 生产默认只读；工具/技能/MCP 变更为 MEDIUM~HIGH，须审批。

## 1 Agent Runtime 与生命周期

- `POST /api/invoke` 入口（AJV strict）→ materialization 隔离工作区 → Sandbox 引擎 `docker create`（cap-drop ALL + 限额 + label）→ `docker exec` → 模型/工具循环（≤512 步）→ SSE/同步 JSON → 轮次快照落盘（CODE_DERIVED）。
- 异步任务：SQLite 队列（并发 8、lease 15min、保留 30 天）。
- 生命周期：安装/更新 → 发现 → 工作空间加载 → 会话调用 → 快照 → 卸载；**发现 ≠ 调用**，最后一步当前 BLOCKED。
- CLI：`ai-agent skillshub private diff / push --dry-run / pull --force --yes`（写操作先看差异）。

## 2 工具注册与调用

- 扩展工具 ZIP 8 个：browser / webSearch / generateImage / inspectImage / publishUrl / webFetch / rg / desktopBrowser（CODE_DERIVED）。
- 工具包只能在服务器本机停服维护（`manage-tools.product.mjs`）；网页"工具管理"只做参数/排序（CODE_DERIVED）。
- 渐进工具加载：先注入核心工具，模型用 `loadTools` 发现其余（0.8.8+）。
- `CUSTOM_TOOL_MANAGEMENT_DISABLED`：`/api/admin/tools/extensions` 与 `/api/admin/tools/mcp/settings` 返回 403（事件加固，VERIFIED）；Workspace 内已启用工具不受影响；安装流程不得依赖该接口。

## 3 MCP 协议

- 0.8.8 起原生配置（HTTP streamable-http / Workspace stdio），旧 `mcp.zip` 退出（CODE_DERIVED）。
- 本人凭据只存当前用户 Token/请求头，不随 Workspace/Agent 复制（CODE_DERIVED）。
- 现场 MCP 编辑入口被禁用 → PENDING（无法运行时枚举配置）；不得因 403 反复重试保存。

## 4 RAG 检索质量

- 运行清单未发现独立向量库/Embedding/Rerank（VERIFIED，NOT_APPLICABLE）。
- 文件/知识类工具与 Workspace 私有文件通道 ≠ 向量 RAG；OXR 是文档解析，Laya 是决策模型，均不是 Rerank/Embedding。
- 因此**不得输出 RAG 召回率/命中率等数值**；若用户坚持存在 RAG，要求提供组件名/端口/配置路径，取得证据后先更新 `references/rag-operations.md`。

## 5 Memory 管理

- 已知：会话轮次/恢复态/压缩态以文件系统分层落盘（CODE_DERIVED）；自动压缩阈值 `autoCompactTokenLimit ≥32000`、默认 160000。
- 长期记忆、跨会话检索策略未取得证据 → PENDING；不得虚构向量 memory 或记忆库配置。

## 6 多 Agent 协作

- 平台是否有原生多 Agent 编排/子 Agent 调度：**PENDING**（无源码、无页面证据）。
- 已知 Sandbox 工作区隔离与工具循环上限；不得据此宣称多 Agent 协作能力。

## 7 任务状态跟踪

- 追踪键：`requestId`（响应头 `X-Request-Id`）、`invocationId`、`sessionId`、`turnId`；`durationMs` 为出站耗时。
- 异步队列 lease/attempt 计数可作状态源（CODE_DERIVED）；未取得现场任务台账 → PENDING。

## 8 权限与工具安全

- 沙箱 `--cap-drop ALL` + 限额 + 隔离失败时明确失败、不回退本机。
- Browser 动作白名单 default-deny（27 项）；密码输入不落快照；空闲 10 分钟退出。
- 私有文件通道逐请求校验成员权限（0.9.1+）；不得绕过平台权限或使用未授权 SSH/RDP。

## 9 质量评估

- 指标口径见 `references/agent-evaluation.md`、`evals/metrics.md`；测试集 `evals/cases.json`。
- 当前 `agent_invocation` BLOCKED → 任务成功率/工具成功率/幻觉率等实测值全部 NOT_TESTED，不得写 PASS。

## 10 禁止项

- 不把 SKILL.md 放进目录就宣称"AI 已加载/已执行"。
- 不依赖被禁用的 admin 接口；不输出 Token/个人数据；不虚构 RAG 或 Memory 组件。
