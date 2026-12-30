# Changelog

## 0.10.4.1-r2 (2026-12-30) — 补齐 0.10.4 安全部署能力与 ops-master 同步（同版本迭代）

- `SKILL.md` §5 新增「0.10.4 安全部署门禁」内联段：ONLYOFFICE 10.0.0 强制 HS256 JWT、`ai-agent-office-net` 隔离、Caddy 8443 白名单、旧 9.4.0 暴露公网时禁止复用卷、0.10.1(r17) 跨版并存与切换顺序；85 行、无地址字面量。
- 新增 `runbooks/office-jwt-hardening.md`（12 节）：从 0.10.1→0.10.4.1 的安全部署全流程、实测坑点（edge/office-net 交叉依赖、主服务 topology 重建）、22/22 验收与回退边界。
- `ops-master` OPS-GUIDE 与 Agent 包同步 0.10.4.1 与最新规范哈希。

## 0.10.4.1 (2026-12-30) — 跟随 Agent 0.10.4.1 安全大版本

- 兼容基线升至 **0.10.4 / 0.10.4.1**：ONLYOFFICE 10.0.0（r19 插件）、强制 HS256 JWT、Caddy 8443 严格白名单、`ai-agent-office-net` internal 隔离、Deploy 0.6.28 / Image 0.5.65 / cli.json 0.2.57；DB 026 不变。
- 新增 `audit/platform-upgrade-0.10.4.1-20261230.md` 与 EV-20261230-01（verify 22/22，新增 `onlyoffice.jwt` 与 `onlyoffice.endpoint.security-boundary`）。
- 安全口径：曾将 9.4.0 ONLYOFFICE 入口暴露公网/不受控网段的实例禁止复用旧持久化卷，须干净重建并轮换凭据；官方不建议回退至 9.4.0。

## 0.10.3-r4 (2026-12-23) — 跨实例迁移实测回写：全量 8060→8065 执行（同版本迭代，替换 0.10.3 标签）

- 按 `runbooks/instance-migration.md` 在 8060→8065 执行全量迁移：技能 26/26（multipart 完整包）、工作空间 20/20、文件 2566/2566、模型 9/9（token 静默）、Agent 1/1；两端 verify 20/20、目标 invoke completed。
- runbook 增补 8 条实测坑点：JSON 单文件上传降级多文件技能（必须 multipart ZIP）、extract 不支持 renameOnConflict、upload 只落根目录需 directory+move、同名文件先子目录后根、超大文件 base64 重置需直拷回退并全树核对、workspaces 响应键为 items、公开库下架技能从已装文件恢复、工作区技能需逐区按来源类型镜像。

## 0.10.3-r3 (2026-12-23) — 新增跨实例数据迁移能力（同版本迭代，替换 0.10.3 标签）

- 新增 `runbooks/instance-migration.md`（12 节标准结构）：迁移单元矩阵（Agent 包 / 技能 / 工作空间文件 / 模型配置 / License / 不迁移项）、双契约、哈希验收、凭据边界、分批顺序与回退。
- `SKILL.md` §5 通用操作行追加迁移入口；规则：整实例 `restore` 仅用于恢复，不得并入运行中实例。
- 依据：8060→8065 双实例实测（技能 install/update 双契约、agenthub zip 导入导出、files 三步含 DELETE 双给、models camelCase、license 文件式激活）。

## 0.10.3-r2 (2026-12-23) — 10 轮 8065 部署实测回写（同版本迭代，替换 0.10.3 标签）

- 以 8060 ops-master 驱动 10 轮（R1–R10）在宿主机新建第二套 0.10.3 环境 `dev-b-next`（8064–8068、独立 sandbox-b 引擎）并完成激活、模型注册、技能/Agent 迁移、文件通道、安全合规、预览、容量基线、回退就绪验收。
- `SKILL.md` §5 内联 W1–W23 实测坑点速查（新实例 invoke 契约、license/文件/技能/Agent 双契约、预览双轨、跨实例状态码不可互推、三层回滚锚点、容量 INITIAL/STABLE 分级）；保留 ≤90 行与无地址字面量门禁。
- 版本坐标仍为 **0.10.3**（遵循 `version_policy: follow-agent-version`），以同版本替换发布 `skill-v0.10.3`；ops-master OPS-GUIDE 同步 W20–W23 并重打包。

## 0.10.3 (2026-12-23) — 版本与 Agent 平台对齐（后续跟随 Agent 版本同号升级）

- **版本策略变更**：自本版起，`ai-agent-master` 技能版本号不再使用独立 2.x 序列，改为**跟随 AI-Agent 平台（Agent）版本同号**：平台 0.10.3 → 技能 0.10.3；后续平台发版时技能同步升为相同版本号并发布 `skill-v<platform-version>` 标签。
- 内容基线承接 2.4.0（SKILL.md 未变更，规范哈希仍为 `bd1110cc…`）：0.10.3 兼容基线、r17→r19 跨版插件并存门禁、DB 026、ONLYOFFICE r19-fonts3、Deploy 0.6.27 / Image 0.5.64 / Software 0.8.2。
- VERSION / manifest / package.json / CHANGELOG / dist 五处同步为 `0.10.3`；compat 矩阵新增 0.10.3 × 0.10.3 VERIFIED 行；ops-master Agent 描述与 OPS-GUIDE 版本表同步为 0.10.3。

## 2.4.0 (2026-12-23) — 0.10.3 兼容基线与跨版插件并存门禁

- 背景：本地实例从 0.10.1.1（r17 插件）跨版升级到 0.10.3（r19 插件），Deploy 0.6.27 前置门禁要求运行中 ONLYOFFICE 具备 `officecli-1.0.156-session.16-r19`；先做 r17/r19 双插件并存再切主服务，全量验收 20/20 通过。
- `SKILL.md` §5：新增「跨版插件并存（Product 0.10.1 r17 → 0.10.2/0.10.3 r19）」段——r19 探测口径、并存顺序、DB 026 不变、`--force` 不绕过插件门禁；延续 2.3.1 分发单元内联先例（router leanness 保持）。
- `manifest.yaml`：`skill_version: 2.4.0`，compatibility 基线升至 0.10.3 / build `20261222.1797915072` / r19-fonts3 / DB 026；新增 2.4.0 × 0.10.3 VERIFIED 矩阵行与 EV-20261223-01/02；审计见 `audit/platform-upgrade-0.10.3-20261223.md`。
- 版本正式落为 2.4.0（tag `skill-v2.4.0`）；VERSION/manifest/package.json/CHANGELOG/dist 五处同步；Skillshub 私有库重传、工作区副本同步与 ops-master 重打包见 `install-verification.md`。

## 2.3.1 (2026-12-18) — 分发侧补齐（内核门槛内联 SKILL.md）

- 背景：Skillshub 分发单元为单文件 SKILL.md，2.3.0 的内核门槛只落在完整包侧（scripts/runbooks/references/模块卡），studio 沙箱 agent 读不到——本版把规则内联进分发单元，补齐 2.3.0 主题在 Skillshub 侧的生效路径。
- `SKILL.md` §5：新增「内核门槛（Product 0.10.x）」段——≥5.6 要求、openat2/ENOSYS 原理、400 通用文案掩盖、`check.py` 门禁（fail 阻断/≤0.9.x warn）、与「升级残留旧字段 400」独立故障模式的区分；路由表 Infrastructure Discovery 行执行入口补 `scripts/check-dependencies/check.py`。router leanness 通过（63 行 ≤90、无地址字面量）。
- `manifest.yaml`：兼容矩阵补 2.3.1 × 0.10.0（DOCUMENTED）行。
- 版本正式落为 2.3.1（2026-12-18，tag `skill-v2.3.1`）；VERSION/manifest/package.json/CHANGELOG/dist 五处同步；Skillshub 私有库重传与运行时复测见 `install-verification.md`。

## 2.3.0 (2026-12-18) — 能力增量（内核版本门槛）

- **背景**：2026-12-18 离线环境（web-0001，内核 `4.19.0-arm64-server`）升级 Product 0.10.0.3 后「工作文件」面板 400 失效——根因是 0.10.x 双引擎 Sandbox 文件通道 `sandbox-execd` 以 **openat2(2)** 受限读写（内核 5.6 引入），4.19 上 ENOSYS，且后端不记 4xx、服务端零痕迹。站点文档（ai-agent-site 11 页）同轮已同步内核 ≥5.6 要求与推荐发行版清单。
- `scripts/check-dependencies/check.py`：新增宿主内核机械判定——`uname -r` 对照目标产品版本（installed-state 或 `AI_AGENT_TARGET_PRODUCT_VERSION`，缺省 0.10.0，fail-closed）：**0.10.x 要求 ≥5.6，低于即 `kernel.level=fail` 且退出码 1（安装前门禁）**；≤0.9.x 仅 warn；不可解析 PENDING 不阻断。判定单测通过（4.19→fail/warn、5.10/7.0→ok、空→PENDING、目标缺省→按 0.10 判）。
- `scripts/discovery/discover.py`：kernel <5.6 时记 gap（0.10.x 文件通道 openat2 依赖）；本机冒烟 PASS（7.0.0-48-generic → 无新增 gap，输出 schema 不变）。
- `runbooks/deploy.md` §4/§5：安装前置条件新增内核项（0.10.x ≥5.6、check.py 门禁）与 `uname -r` 检查项。
- `references/troubleshooting.md` §7：新增「升级 0.10.x 后文件面板 400——内核缺 openat2」条目（症状/根因/验证/处置/现场证据；含与升级残留旧字段 400 的区分提示）。
- `references/environment-baseline.md`：登记内核要求（本机 7.0.0-43-generic 满足，VERIFIED）。
- `manifest.yaml`：兼容矩阵新增 **2.3.0 × 0.10.0（DOCUMENTED）** 行；**补录缺失的 2.2.1 × 0.10.0（VERIFIED）行——修复既有 `tests/compatibility` FAIL**；证据账本新增 EV-20261218-01（内核 openat2 要求）。
- 版本正式落为 2.3.0（2026-12-18，tag `skill-v2.3.0`）；VERSION/manifest/package.json/CHANGELOG/dist 五处同步。

## 2.2.1 (2026-12-17) — 能力增量（沙箱扩展包）

- 新增 `skills/sandbox-packages.md`、`references/shared-software.md`、`runbooks/sandbox-packages.md`：覆盖 catalog 判定、Profile 勾选、离线 wheel、老容器原地补装与批量脚本。
- 扩展包任务强制读取在线文档 `https://zhubao315.github.io/ai-agent-master/deploy-ops/config/sandbox/python-pptx/` 与 `custom-packages/`，避免遗漏判定、离线步骤与老容器修复。
- README 增加 GitHub Pages 地址；现场验证 python-pptx 1.0.2、63 个老容器补装成功。
- 版本正式落为 2.2.1（2026-12-17，tag `skill-v2.2.1`）；Skillshub 私有库已实测更新并通过空环境 invoke 验证（见 `install-verification.md`）。

## 2.2.0 (2026-12-15)

### Changed

- 平台基线从 0.9.3 适配到 **Product 0.10.0 + 0.10.0.3 主镜像补丁**：程序 `20261210.1796932157`、数据库 `022_workspace_project_registry`、平台基础 `20261210.standard.1`（24 项）、ONLYOFFICE `9.4.0-session.16-r8-fonts3`（r14 插件）、CLI Deploy 0.6.22 / Image 0.5.54 / Software 0.8.0。
- `runbooks/upgrade.md`、`runbooks/rollback.md`、`references/{upgrade-guide,rollback-guide,environment-baseline,deployment-guide,platform-architecture}.md` 按 2026-12-14 本地实例实机升级过程重写；保留 0.9.3 历史路径说明。
- `manifest.yaml` 兼容矩阵新增 2.2.0 × 0.10.0（DOCUMENTED：平台升级 VERIFIED、技能运行时复测 PENDING），证据账本新增 EV-20261214-01/02。

### Added

- `audit/platform-upgrade-0.10.0-20261214.md`：0.9.3 → 0.10.0/0.10.0.3 的实测证据（备份、DB 迁移、健康检查、ONLYOFFICE 验收、已知 `edge.endpoint.crt-policy` 差异、回退点）。
- `releases/docs/RELEASE-NOTES-V2.2.0.md`：本版本发布说明。
- 维护 CLI 依赖离线解析步骤（包内 `host-tools/npm-cache`，解决 `ajv` 等缺失）。

### Known Limitations

- 技能在 0.10.0 上的上传/发现/工作空间加载尚未复测 → PENDING，需授权后重跑 `install-verification.md`。
- `agent_invocation` 仍 BLOCKED；`verify --scope all` 的 `edge.endpoint.crt-policy` 为升级前已存在的策略差异，不作为回归。


## 2.1.0 (2026-12-10)

### Added

- 正式集成 `LLM Capacity Planner`：本地大模型容量评估、权重与 KV Cache、并发换算、Dense/MoE、长上下文、量化、TP/PP/DP/EP、BOM/拓扑、测试生产、成本/TCO、Benchmark 与数据治理。
- `scripts/llm_capacity/` + `scripts/llm_capacity_planner.py`：确定性 CLI；缺失/冲突输入不伪装确定性；无实测不输出 SLA/价格/兼容性。
- `references/llm-capacity/`：模型、硬件、加速器、引擎、兼容性、来源、公式、场景、Benchmark、设计与数据状态。
- 国产异构算力数据库：57 accelerator records；单芯片/板卡/服务器/超节点/CPU 底座；华为昇腾、寒武纪、昆仑芯、平头哥、海光、沐曦、摩尔线程、壁仞、燧原、天数智芯、算能、景嘉微等候选。
- 推理引擎数据库：vLLM、SGLang、TensorRT-LLM、LMDeploy、MindIE、vLLM-Ascend、SGLang Ascend、MagicMind、llama.cpp、Ollama、MLX-LM、MLC-LLM、Triton 等；TGI 记录归档不推荐。
- `EngineSelector` / `AcceleratorSelector`：硬门槛优先 + 加权评分；official / vendor / community / experimental / planned / unsupported / unknown；`real_machine_verified` 与 `production_ready_candidate` 分离。
- 企业级场景：50 并发 / 70B BF16；多模型；国产替代；测试生产；成本；Benchmark；三轮 + Red Team + regression 测试证据。
- Runbooks：`llm-capacity-assessment`、`llm-engine-selection`、`llm-production-acceptance`、`llm-benchmark-testing`。
- SKILL / CAPABILITY_MATRIX 路由更新；CI 增加容量三轮、回归与数据治理门禁。

### Improved

- 保留 remote v2.0.0 的 Infrastructure Discovery、GPU Capacity、ModelOps、AgentOps、Observability、SRE、Evaluation、21-check validation、schema、installer 与 release governance。
- 不破坏既有 `scripts/capacity/estimate.py`；新 `scripts/llm_capacity_planner.py` 作为更深入的本地大模型容量评估入口。
- 版本号、manifest、package、dist、checksums、docs 对齐 2.1.0。

### Fixed

- 不把理论显存下界写成 SLA。
- 不把 MoE active_parameters 误当 total_parameters。
- GQA/MQA/MLA/hybrid/CED 分流；未知结构拒绝精确 KV。
- 量化权重 vs KV 量化区分；量化元数据显式标 estimated。
- 未知硬件、版本、量化、性能、价格、兼容性保持 PENDING/UNKNOWN。

### Known Limitations

- `agent_invocation` BLOCKED。
- Benchmark catalog 无真实数据；真实 H200/B200/Ascend/国产 NPU Benchmark NOT_TESTED。
- 国产硬件多数规格 confidence=D；不宣称实机或 production_ready。
- 自动数据更新只有 governance/diff 基础，未接定时抓取 + 自动 PR。
- BOM 费用参数化；无真实询价不输出报价。

## 2.0.0 (2026-12-07)

- MAJOR：SKILL.md 收敛为路由入口（57 行），新增 `skills/` 七张模块卡；技术知识按需加载。
- 新增七个专业模块：Infrastructure Discovery、GPU & AI Capacity Engineering、ModelOps、AgentOps、AI Observability、SRE & Reliability、Agent Evaluation。
- 新增 `schemas/`（产物契约）、`examples/`（脱敏报告与架构）、`evals/`（12 条测试集 + 离线评分器）。
- 新增只读采集器：`scripts/discovery/discover.py`、`scripts/capacity/estimate.py`、`scripts/observability/probe.py`；事实与推测分离。
- 新增 `runbooks/modelops.md`、`agentops.md`、`fault-scenarios.md`（9 场景五段式，全部 NOT_TESTED）、`postmortem.md`。
- 验证框架由 14 项扩展到 21 项；CI 增加 schema、评测、采集器冒烟与场景完整性门禁。
- 新增 `releases/v1.1.0/` 归档；tag `skill-v1.0.0`、`skill-v1.1.0` 不改写。
- 已知限制不变：`agent_invocation` BLOCKED；RAG/向量库 NOT_APPLICABLE；无产品源码仓库；场景全部 NOT_TESTED。

## 1.1.0 (2026-12-07)

- 新增 `ENGINEERING_STANDARDS.md`：六态证据账本、FDE 上下文、Runbook Schema、风险分类、人工审批、兼容性矩阵、验证框架、发布治理。
- 新增 `CAPABILITY_MATRIX.md` 与 Observability、Reliability Engineering、Agent Evaluation、Lifecycle Governance 四个模块参考。
- 统一验证框架 `scripts/validate-skill/validate.py`：14 项检查，结果区分 PASS/FAIL/BLOCKED/NOT_TESTED/NOT_APPLICABLE；替换兼容性空断言。
- 安全加固：默认校验 TLS、凭据不进入 argv、脚本不用 `shell=True`、安装器路径护栏与 `--dry-run`。
- 新增 `releases/v1.0.0/` 归档（取自 tag `skill-v1.0.0`），历史发布资产不改写。
- CI 扩展为验证框架 + 兼容性 + 结构 + ShellCheck + SHA256 + 安装器检查。
- 已知限制保持不变：`agent_invocation` 仍为 BLOCKED；RAG/向量库不适用；无产品源码仓库。

## 1.0.0 (2026-11-24)

- 基于真实环境完成 Phase 1 审计（`audit/` 7 份报告），明确 9090 为文档站、产品实例为 38060/8060、产品源码仓库缺失等受阻项。
- 实测原生 Skillshub 上传/读取/删除往返，确认平台支持标准 SKILL.md frontmatter 格式。
- 建立技能骨架、manifest、原生安装/卸载/验证脚本与结构校验脚本。
- 参考文档与 runbook 仅依据已验证证据编写，未验证项标注「待确认」。
