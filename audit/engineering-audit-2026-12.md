# 工程审计报告（Stage 1，2026-12-07）

> 审计对象：本仓库 `main` HEAD `854a577c2d469ee1ac99a7bb01d35fb4ade26b49`（与远端一致）。
> 方法：读取全部 59 个 tracked 文件（含 audit/references/runbooks/scripts/tests/deploy/bin/dist/workflow），不依赖 README 推断。
> 证据状态采用本仓库既有口径：已验证 / 代码推导 / 待确认 / 不适用。审计为静态只读，未连接产品实例、未执行任何生产操作。

## 1. 仓库文件清单（已验证）

| 目录/文件 | 数量 | 职责 |
|---|---|---|
| `SKILL.md`, `README.md`, `manifest.yaml`, `VERSION`, `CHANGELOG.md`, `package.json`, `LICENSE`, `install-verification.md`, `.gitignore` | 9 | 入口、元数据、安装验证记录 |
| `audit/` | 7 | 平台/架构/服务/资源/依赖/风险/Skill Runtime 审计 |
| `references/` | 16 | 专业参考（环境、容量、GPU、模型、推理、Agent、RAG、部署、性能、排障、升级、回滚、备份、安全、服务依赖） |
| `runbooks/` | 10 | 标准操作流程（均 12 节） |
| `scripts/` | 4 | 依赖检查、资源采集、服务采集、结构校验 |
| `tests/` | 4 | 结构测试、兼容性测试、安全用例、场景用例 |
| `deploy/`, `bin/`, `dist/` | 3+1+4 | 安装/卸载/验证脚本、npm 一键安装器、发布产物 |
| `.github/workflows/test.yml` | 1 | CI |

## 2. 现有架构图（已验证：仓库内没有独立架构图文件）

架构事实分散在 `audit/architecture.md`、`audit/services.md`、`references/platform-architecture.md`、`references/services-and-dependencies.md`。据其整理的现状图：

```
219.142.87.233:9090 ── Caddy ──> Hugo 1313            [文档站，非产品后台]
219.142.87.233:38060 ── host Caddy ──> edge:8060 ──> ai-agent server:3190
                                          ├── docx-rewriter:3191 ──> ONLYOFFICE
                                          ├── quse-gateway:3456
                                          └── Sandbox engine (/run/docker-sandbox/api)
                                                        └── Workspace / Browser
ai-agent server ──(HTTP OpenAI-compatible)──> 本地模型网关 :808 / :18087(待确认)
数据层: SQLite /data/ai-agent-next/runtime/db/ai-agent.sqlite + ONLYOFFICE 容器卷
```
> 缺口：无 `architecture.svg`/Mermaid 源文件，无法随代码审查自动更新。建议新增可版本化的 Mermaid 架构图。

## 3. 功能模块清单（已验证）

审计 7 · 参考 16 · Runbook 10 · 脚本 4 · 测试 2 个可执行 + 2 个用例表 · 部署脚本 3 · 安装器 1 · 发布产物 4 · CI 1。
已覆盖：平台发现、容量/GPU、模型与推理、Agent Runtime/工具/MCP、RAG 核查（结论为不适用）、部署/升级/回滚/备份、安全、健康检查、故障响应、性能。
未覆盖（任务书要求）：Observability（Metrics/Logs/Traces 独立视图）、Reliability Engineering（SLI/SLO/错误预算/故障演练）、Agent Evaluation（任务成功率/工具成功率/延迟/成本/人工接管率）、Lifecycle Governance（灰度/发布门禁）、统一证据账本、FDE 上下文、风险分类、人工审批门禁、兼容性矩阵、验证框架、发布治理。

## 4. 重复内容与职责重叠（已验证）

| 位置 | 现象 | 建议 |
|---|---|---|
| `README.md:33-37` vs `SKILL.md:8-47` vs `install-verification.md:8-24` | 同一验证结论重复 3 处，改一处易遗漏 | 以 `manifest.yaml.validation` 为唯一事实源，其他位置只引用 |
| `audit/architecture.md`、`audit/services.md`、`audit/dependencies.md` vs `references/platform-architecture.md`、`references/services-and-dependencies.md`、`references/environment-baseline.md` | 架构/服务/资源事实在 audit 与 references 双写 | audit 保留原始证据，references 只写判断方法并链接 audit |
| `references/upgrade-guide.md` vs `runbooks/upgrade.md`；`rollback-guide.md` vs `runbooks/rollback.md` | 步骤与风险重复 | reference 保留背景与边界，runbook 保留可执行步骤与记录表 |
| `dist/SKILL.md`、`dist/manifest.yaml` 与仓库根目录同名文件逐字节相同 | 人工同步，无 CI 校验 | 增加 dist 同步校验并纳入 SHA256SUMS |

## 5. 关键设计缺陷（证据 → 建议）

1. **兼容性测试是空断言**：`tests/compatibility/test_compatibility.py:11-14` 打印 `INFO only, no assertion` 并 `sys.exit(0)`，无法发现版本漂移。→ 改为对比 manifest 与实际证据，无法获取时输出 `BLOCKED/NOT_TESTED` 而非静默通过。
2. **结构测试弱于文档声明**：`README.md:36-37` 宣称"结构/场景/兼容/安全测试"，但 `tests/structure/test_structure.py:6-24` 仅检查文件存在、frontmatter、版本一致与 SKILL.md 内引用；未校验全库 Markdown 链接、runbook 必填章节、脚本语法。→ 扩展为统一验证框架并输出分项状态。
3. **无统一证据账本/上下文/门禁**：全库无 Evidence Ledger、FDE Context、Risk Classification、Human Approval、Compatibility Matrix、Release Governance 的结构化定义；证据口径散落在各文件前言。→ 建立单一标准文件并在 manifest 中提供机器可读字段。
4. **CI 覆盖不足**：`.github/workflows/test.yml:13-15` 只跑 validate、structure、npm install；未运行兼容性、安全扫描、链接检查、SHA256、安装/卸载测试。→ 分阶段补齐，并将"静态检查通过"与"业务验证通过"分开表述。
5. **安装通道降低 TLS 安全**：`deploy/install.sh:13`、`deploy/uninstall.sh:9`、`deploy/verify-install.sh:10` 使用 `curl -k`，在发送密码/会话 Cookie 时禁用证书校验。→ 默认校验证书，仅允许显式 `AI_AGENT_INSECURE_TLS=1` 且打印警告。
6. **凭据经命令行参数传递**：`deploy/install.sh:14` 将 `$PASSWORD` 作为 `python3 -c` 的 argv，进程列表可见。→ 改为经 stdin/环境变量传递，不进入 argv。
7. **安装器卸载缺少路径护栏**：`bin/install.js:43` 对 `OPENCODE_SKILLS_DIR`/`OINK_SKILLS_DIR` 派生路径直接 `fs.rmSync(..., recursive)`；虽然有固定子目录名，仍应拒绝空值/根路径。→ 增加路径白名单与 `--dry-run` 输出。
8. **Python 脚本使用 `shell=True`**：`scripts/check-dependencies/check.py:5`、`collect-resources/collect.py:5`、`collect-service-status/collect.py:5` 虽为固定命令，但不符合静态分析规范。→ 改用 `subprocess.run([...])` 参数列表。
9. **PyYAML 依赖未声明**：`package.json:26` 与 `scripts/validate-skill/validate.py:3` 依赖 `yaml`，但仓库无 requirements 文件（CI 靠 `pip install pyyaml`）。→ 声明 `requirements-dev.txt` 或在校验器中提供 stdlib 回退。
10. **元数据漂移**：`manifest.yaml:20` `source.commit=c0100f4…` 与 HEAD `854a577…` 不一致；`verified_at=2026-11-24` 早于最新治理提交；`CHANGELOG.md` 仅记录 1.0.0，未记录后续治理提交。→ 增加"元数据同步"检查与发布时更新流程。
11. **完整性覆盖不足**：`dist/SHA256SUMS` 只覆盖 SKILL.md/manifest.yaml/VERSION 三项，不覆盖 runbooks/references/scripts。→ 发布时生成全包校验清单。
12. **无技能包自身的升级/回滚方案**：只描述产品升级回滚，未描述技能版本升级与回滚。→ 增加 Release Governance 与回滚方案。

## 6. 安全风险（已验证）

| 风险 | 证据 | 等级 | 建议 |
|---|---|---|---|
| 生产拓扑外泄：内外网 IP、端口、systemd 单元名、数据路径写入公开文档 | `SKILL.md:3,14-16,57-58`；`manifest.yaml:6-9,27`；`audit/*.md`；`references/*.md`；`runbooks/*.md` | 高 | 后续版本把具体值移至私有证据登记；公开文档保留占位符与取值来源。本次不删除既有有效知识，只新增标注 |
| 禁用 TLS 校验证书 | `deploy/install.sh:13` 等 | 高 | 默认校验，例外需显式开关与警告 |
| 密码进入进程参数 | `deploy/install.sh:14`、`uninstall.sh:10`、`verify-install.sh:11` | 中 | 改 stdin/env |
| 凭据文件路径写入公开文档 | `references/gpu-management.md:4`、`references/model-management.md:3` 等提及 keys env 路径 | 中 | 保留"受控 env"表述，不再新增具体路径 |
| 无密钥扫描 CI | `.github/workflows/test.yml` 全文 | 中 | 增加敏感信息扫描作业 |
| 文档含破坏性命令示例 | `runbooks/restart.md:7`、`rollback.md:7`、`upgrade.md:7` | 中 | 统一加"需审批 + 备份 + dry-run"门禁标记 |

## 7. 文档与实现不一致（已验证）

| # | 文档 | 实现/事实 | 建议 |
|---|---|---|---|
| 1 | `README.md:33` "8 份真实环境审计报告"；`CHANGELOG.md:5` "7 份" | 实际 7 份（`audit/` 目录） | 统一为 7 |
| 2 | `manifest.yaml:20` commit `c0100f4…` | HEAD `854a577…` | 更新为实际 HEAD，并增加 CI 检查（允许 source.commit 记录审计时点，但须标明） |
| 3 | `README.md:37` "结构/场景/兼容/安全测试" | 场景/兼容/安全均为 Markdown 用例表，无自动断言（兼容测试为空断言） | 明确区分"自动检查"与"人工用例" |
| 4 | `install-verification.md:19-21` 真实调用受阻 | `manifest.yaml:36` BLOCKED，一致，但无复验责任人/触发条件 | 补齐复验条件与状态迁移规则 |
| 5 | `SKILL.md:25` 证据状态为 4 类中文标签 | 任务书要求 6 类统一状态 | 增加英文状态映射，不删除中文口径 |

## 8. 测试覆盖缺口（对照任务书 14 项）

| 检查项 | 现状 |
|---|---|
| YAML frontmatter | PASS（`validate.py`、`test_structure.py`） |
| Manifest schema | PARTIAL（仅版本字段与 skill_version） |
| Markdown 链接 | NOT_TESTED |
| 文件引用完整性 | PARTIAL（`test_structure.py` 只查 SKILL.md 内引用） |
| Runbook 必填章节 | PARTIAL（人工 12 节，未自动校验） |
| ShellCheck / 脚本静态分析 | NOT_TESTED（本机 shellcheck 不可用 → BLOCKED） |
| 敏感信息扫描 | NOT_TESTED |
| 外部 URL 安全检查 | NOT_TESTED |
| 安装/升级/卸载测试 | NOT_TESTED（CI 只 `npm install . --ignore-scripts`） |
| SHA256 完整性 | PARTIAL（仅 dist 三项，CI 未执行） |
| Windows/Linux 兼容 | NOT_TESTED |
| 生产高风险拦截 | NOT_TESTED（仅文档流程约束） |
| Agent 路由/技能触发 | NOT_TESTED（`agent_invocation: BLOCKED`） |
| 真实场景验收 | NOT_TESTED（用例表全为"待执行"） |

> 约定：结构检查 PASS 不得表述为业务功能验证 PASS。

## 9. 版本与兼容性风险（已验证）

- 无 Semantic Versioning 政策、Release Notes、发布前安全审计记录；`CHANGELOG.md` 止于 1.0.0。
- 版本出现于 `VERSION`、`manifest.yaml:2`、`package.json:3`、`dist/VERSION`、`dist/manifest.yaml:2` 五处；CI 仅校验根目录 manifest 与 VERSION，dist 未校验。
- `compatibility.supported_versions: "0.9.3（其它版本待验证）"` 非结构化，缺少平台版本 × 技能版本矩阵与升级路径。
- 技能包自身无升级/回滚兼容检查：跨版本安装可能覆盖已有私有技能（`overwrite=true`）。
- 历史发布资产由 git tag `skill-v1.0.0` 保留，升级时必须不改写该 tag。

## 10. 修改优先级（供 Stage 2-6 执行）

P0：统一证据状态/标准、修兼容性空断言、TLS 与凭据传递、CI 增加静态检查。
P1：可验证的 manifest schema/链接/runbook 章节/SHA256/安装卸载测试；增加 Observability、Reliability、Agent Evaluation、Lifecycle Governance 模块。
P2：架构图、元数据同步、版本矩阵与 Release Notes。
