# 验证报告（ai-agent-master）

> 由 `python3 scripts/validate-skill/validate.py` 生成结果摘要。状态定义见 `ENGINEERING_STANDARDS.md` §7。
> 约定：结构检查 PASS 不等于业务功能验证 PASS；BLOCKED / NOT_TESTED 不得写成 PASS。

## 本次结果（开发中快照，发布前更新）

| # | 检查 | 状态 | 说明 |
|---|---|---|---|
| 1 | YAML Frontmatter | PASS | name + description 齐全 |
| 2 | Manifest Schema | FAIL（待 Stage 6 同步 dist） | 六态、五处版本一致；dist 副本待同步 |
| 3 | Markdown 链接与引用 | FAIL（待报告文件补齐） | 本地引用可解析；外部现场路径 NOT_TESTED |
| 4 | Runbook 必填章节 | PASS | 10 × 12 节 |
| 5 | 脚本静态分析 | BLOCKED | shellcheck 未安装；其余静态检查 PASS |
| 6 | 敏感信息扫描 | BLOCKED | 未发现凭据字面量；历史拓扑需人工复核 |
| 7 | 外部 URL 安全 | BLOCKED | 明文 http 引用需复核 |
| 8 | 安装/升级/卸载 | BLOCKED | 本地安装器 dry-run PASS；Skillshub API 需凭据 |
| 9 | SHA256 完整性 | PASS | dist 三项校验通过（发布时扩至全包） |
| 10 | Windows/Linux 兼容 | NOT_TESTED | 静态路径安全 PASS；无 Windows runner |
| 11 | 高风险操作拦截 | PASS | 5 个含破坏性命令的文件均带审批/备份/dry-run 标记 |
| 12 | Agent 路由/触发 | BLOCKED | `agent_invocation` 仍 BLOCKED |
| 13 | 真实场景验收 | NOT_TESTED | 需授权环境 |
| 14 | 结构与业务验证区分 | PASS | 报告约定生效 |

## 不可自动验证项

- 真实 Skillshub 上传/调用、模型服务恢复后的 `/api/invoke` 复验 → BLOCKED（需授权 + 模型上游恢复）。
- 场景用例表 → NOT_TESTED（不得用模拟结果替代）。

最终发布结果见 `RELEASE_NOTES.md`。
