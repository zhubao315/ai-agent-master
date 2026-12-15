# AgentOps 标准操作流程

> 证据：`references/agentops.md`、`references/agent-runtime.md`、`references/rag-operations.md`、`audit/skill-runtime-audit.md`。生产默认只读；安装/工具/配置为变更，须审批 + 备份 + dry-run。

## 1 适用版本

- Product 0.10.0 / 0.10.0.3（见 `manifest.yaml#compatibility`）；Skillshub 原生 SKILL.md 格式已实测往返成功。
- 真实会话调用仍 BLOCKED；本 runbook 的调用验收步骤在模型服务恢复后执行。

## 2 操作环境

- 产品实例 + Sandbox 引擎；追踪键四级 ID；工具/ZIP 维护入口在服务器本机（停服维护）。
- 事件加固：`CUSTOM_TOOL_MANAGEMENT_DISABLED` 使扩展工具/MCP admin 接口 403；加固单元不得停用。

## 3 风险等级

- **MEDIUM**：安装/更新/删除私有技能（写入产品实例，可回退）。
- **HIGH**：工具 ZIP 更换、MCP 配置、权限变更、绕过隔离的尝试（默认禁止）。
- **LOW**：只读查看技能列表、工具清单、任务状态。

## 4 前置条件

- 审批单、测试环境往返验证（上传→读取→删除）、旧 contentHash 备份、公共技能计数基线。
- 凭据仅环境变量；不输出 Token/个人数据；不接触被禁用 admin 接口。

## 5 需要检查的信息

- `/api/skillshub/public` 计数（基线 23）、`/api/skillshub/private` 列表、`/skills/status` 同步状态与 contentHash。
- 工具清单（扩展工具 ZIP 8 个）、Workspace 已启用工具、MCP 配置存在性（403 时标 PENDING）。
- 任务四级 ID 与 `durationMs`；RAG/向量服务清单（现网为空）。

## 6 具体操作

1. 技能安装：`deploy/install.sh` → `deploy/verify-install.sh`；手工 API 用 `{"content":..., "overwrite":true}`。
2. 更新：先记录旧 contentHash，重复上传并读回比对；失败按备份恢复。
3. 工具/MCP 诊断：先确认 403 是否来自事件加固；不得反复重试保存或改账号权限绕过。
4. 调用验收：在授权环境发起一次真实会话，记录四级 ID；发现 ≠ 调用。
5. RAG/Memory 问询：按 `references/agentops.md` §4/§5 说明适用边界；无证据不生成命令。
6. 质量评估：用 `evals/cases.json` + `evals/runner.py` 离线评分；真实调用结果到位后再计算指标。

## 7 实际命令

```bash
export AI_AGENT_USER=<受控环境注入>
export AI_AGENT_PASSWORD=<受控环境注入>
./deploy/verify-install.sh
python3 scripts/validate-skill/validate.py --quick
python3 evals/runner.py --results <结果文件.json>
# 真实调用 /api/invoke 当前 BLOCKED，恢复后按测试环境已验证写法执行
```

## 8 预期结果

- 上传 200、读回逐字节一致、私有技能可发现、公共技能计数不变。
- 工作空间 `syncToPrivateState: synced` 且 contentHash 一致；临时资源已清理。
- 真实调用（若执行）有输出与四级 ID；否则明确 BLOCKED。

## 9 验收标准

- [ ] 审批、备份、dry-run、旧 contentHash 齐全；加固单元仍 active。
- [ ] 安装/读回/发现通过；真实调用通过或标 BLOCKED（不得写 PASS）。
- [ ] 无凭据、无个人数据外泄；RAG/Memory 虚构项为零。

## 10 失败处理

| 现象 | 处置 |
|---|---|
| 400「请提供SKILL.md frontmatter」 | 补 `name` + `description` 后重传 |
| 403 `CUSTOM_TOOL_MANAGEMENT_DISABLED` | 实例级策略，停止重试，按加固流程上报 |
| 工作空间 contentHash 不一致 | 重新上传同一介质；仍失败则上报，不删数据目录 |
| `/api/invoke` 400 / 上游不可达 | 标 BLOCKED，定位模型服务，不得宣称技能缺陷 |
| 组件/工具"找不到" | 先核对是否属被禁用接口或 RAG/Memory 不适用，不虚构配置 |

## 11 回滚步骤

- `./deploy/uninstall.sh` 或 `DELETE /api/skillshub/private/{skillName}`；只删本次私有技能。
- 复查公共技能计数、加固单元状态、工作空间同步状态；数据库/应用回滚分别制定。

## 12 操作记录

| 时间 | skillName | 审批人 | 旧 contentHash | 安装/读回 | 真实调用 | 回滚点 | 遗留项 |
|---|---|---|---|---|---|---|---|
| | | | | | | | |
