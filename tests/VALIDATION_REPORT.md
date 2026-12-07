# 验证报告（ai-agent-master 2.0.0）

- 运行时间：2026-12-07
- 命令：`python3 scripts/validate-skill/validate.py`
- 状态定义：`ENGINEERING_STANDARDS.md` §7。约定：结构检查 PASS 不等于业务功能验证 PASS。
- 汇总：**PASS=14 FAIL=0 BLOCKED=5 NOT_TESTED=2 NOT_APPLICABLE=0**（21 项检查）

| # | 检查 | 状态 | 证据/说明 |
|---|---|---|---|
| 1 | YAML Frontmatter | PASS | name + description 齐全 |
| 2 | Manifest Schema | PASS | 六态、五处版本一致（2.0.0）、dist 同步、v2 字段齐全 |
| 3 | Markdown 链接与文件引用 | PASS | 294 条本地引用可解析；10 条外部文档路径 NOT_TESTED |
| 4 | Runbook 必填章节 | PASS | 14 个 runbook × 12 节 |
| 5 | Shell/Python 静态分析 | BLOCKED | py_compile / bash -n / node --check 通过；shellcheck 未安装 |
| 6 | 敏感信息扫描 | BLOCKED | 无凭据字面量；21 个文件含历史拓扑/地址，需人工复核 |
| 7 | 外部 URL 安全 | BLOCKED | 21 处明文 http 引用需复核 |
| 8 | 安装/升级/卸载 | BLOCKED | 安装器 `--check-only`/`--dry-run` PASS；Skillshub API 需凭据 |
| 9 | SHA256 完整性 | PASS | dist 三项 + 根级 108 个 tracked 文件全部通过 |
| 10 | Windows/Linux 兼容 | NOT_TESTED | 静态路径安全通过；无 Windows runner |
| 11 | 生产高风险操作拦截 | PASS | 6 个含破坏性命令的文件均带审批/备份/dry-run 标记 |
| 12 | Agent 路由/技能触发 | BLOCKED | `agent_invocation` 仍 BLOCKED |
| 13 | 真实场景验收 | NOT_TESTED | 九场景未执行，未用模拟结果替代 |
| 14 | 结构与业务验证区分 | PASS | 报告约定生效 |
| 15 | v2 目录结构 | PASS | 10 个目录齐全 |
| 16 | SKILL.md 路由精简 | PASS | 57 行、7 张模块卡、无地址字面量 |
| 17 | 产物 Schema 校验 | PASS | `evals/cases.json` 符合 artifacts.schema.json |
| 18 | 评测评分器单测 | PASS | 8 项合成数据单测通过；self-test 带 SYNTHETIC 标记 |
| 19 | v2 采集器冒烟 | PASS | discovery / capacity / observability 输出合法 JSON |
| 20 | 九故障场景 | PASS | 五段式齐全、状态全部 NOT_TESTED |
| 21 | 事实/推测分离 | PASS | 示例发现报告含 Facts / Inferences / Gaps |

## 明确不写 PASS 的项

- Agent 真实调用、Skillshub API 安装/删除 → BLOCKED（需凭据 + 模型上游恢复）。
- 九个故障场景、真实评测指标 → NOT_TESTED（无授权测试实例）。
- shellcheck、Windows 执行、历史拓扑脱敏复核 → BLOCKED / NOT_TESTED。
- RAG / 向量库 → NOT_APPLICABLE（运行清单未发现该服务）。
