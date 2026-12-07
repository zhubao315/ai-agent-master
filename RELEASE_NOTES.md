# Release Notes — ai-agent-master 1.1.0

- 日期：2026-12-07（SemVer MINOR：新增模块与工程能力，不改变既有职责边界）
- 历史版本：`skill-v1.0.0` tag 与 `releases/v1.0.0/` 归档保持不变，未改写。

## 变更摘要

1. 工程标准：`ENGINEERING_STANDARDS.md`（六态证据账本、FDE 上下文、Runbook Schema、风险分类、人工审批、兼容性矩阵、验证框架、发布治理），`manifest.yaml` 增加机器可读字段。
2. 能力模块：`CAPABILITY_MATRIX.md`；新增 Observability、Reliability Engineering、Agent Evaluation、Lifecycle Governance 四份 references。
3. 验证：统一验证框架 14 项检查，结果区分 `PASS/FAIL/BLOCKED/NOT_TESTED/NOT_APPLICABLE`；替换原兼容性空断言。
4. 安全：默认校验证书、凭据不进入 argv、脚本不用 `shell=True`、安装器路径护栏与 `--dry-run`。
5. 发布：全包根级 `SHA256SUMS` + `dist/SHA256SUMS`，CI 扩展。

## 兼容性

| 技能版本 | 平台版本 | 状态 | 证据 |
|---|---|---|---|
| 1.0.0 | 0.9.3 | VERIFIED（安装/发现/工作空间加载；调用 BLOCKED） | `audit/platform-audit.md`、`install-verification.md` |
| 1.1.0 | 0.9.3 | VERIFIED（同一运行基线，仅工程能力变更） | `manifest.yaml#compatibility_matrix` |
| 任一 | 其它版本 | PENDING，禁止高风险操作 | 未取得证据 |

## 验证结果摘要（详见 `tests/VALIDATION_REPORT.md`）

- 结构类：frontmatter、manifest schema、链接/引用、runbook 章节、高风险门禁标记 → PASS。
- 环境类：Skillshub API 安装/调用 → BLOCKED（需凭据 + 模型上游恢复）；真实场景 → NOT_TESTED。
- 工具类：shellcheck 未安装 → BLOCKED（不伪造 PASS）；Windows runner 缺失 → NOT_TESTED。
- 安全扫描：无凭据字面量；历史拓扑/地址需人工复核 → BLOCKED。
- 约定：静态结构 PASS 不等于业务功能验证 PASS。

## 安全审计

| 项 | 状态 | 结论 |
|---|---|---|
| 凭据传递 | PASS | 仅环境变量，不进入 argv、日志、文件 |
| TLS | PASS | 默认校验证书；`AI_AGENT_INSECURE_TLS=1` 显式例外并告警 |
| 脚本静态分析 | BLOCKED | shellcheck 未安装；py_compile / bash -n / node --check 通过 |
| 敏感信息扫描 | BLOCKED | 无凭据字面量；公开文档含历史 IP/路径，人工复核待办 |
| 生产只读默认 | PASS | manifest `constraints.production_readonly_by_default: true` |
| 高风险操作门禁 | PASS | 含破坏性命令的文件均带审批/备份/dry-run 标记 |

> 未发现实际泄漏的凭据；未把内部 IP、Token 或生产拓扑新增到公开文档。

## 升级与回滚

- 升级：`npm install -g github:zhubao315/ai-agent-master#skill-v1.1.0`，或按 `runbooks/install.md` 走原生 Skillshub API；安装前记录旧 `contentHash` 与版本。
- 验证：`deploy/verify-install.sh`、`python3 scripts/validate-skill/validate.py`、`sha256sum -c SHA256SUMS`。
- 回滚：删除本次私有技能（`deploy/uninstall.sh` 或 `DELETE /api/skillshub/private/ai-agent-master`），复查公共技能计数；或回退到 `skill-v1.0.0` 标签资产。
- 不改写历史 tag；不在未取得审批时执行生产变更。

## 已知限制（不得宣称已验证）

- `agent_invocation` 仍为 BLOCKED（模型上游不可达），不得宣称智能体已按技能完成真实任务。
- RAG/向量库运维为 NOT_APPLICABLE（运行清单未发现该服务）。
- 无产品后端源码仓库，源码级 Diff/CI 不在此包范围。
- 远端发布与 GitHub Release 创建需仓库 owner 执行（本工作未推送、未创建远端 release）。
