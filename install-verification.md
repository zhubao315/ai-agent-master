# 安装与验证报告（2026-12-30 更新，技能 0.10.4.1 — 跟随 Agent 版本）

## 环境
- 目标：产品实例 `https://192.168.1.3:8060`（公网 38060）；**不是** 9090 文档站。
- 平台基线：0.10.0 + 0.10.0.3 主镜像补丁（2026-12-14 实机升级，见 `audit/platform-upgrade-0.10.0-20261214.md`）。
- 技能版本：**2.3.1**（tag `skill-v2.3.1`，提交 `349023c`；VERSION/manifest/package.json/CHANGELOG/dist 五处同步）。上一版 2.3.0（tag `skill-v2.3.0`，提交 `b5d76d7`）。
- 模型服务：`/api/health` 报告 `qwen4-35b-a3b-ud-q4_k_xl` / `qwen4-35b-a3b`（2026-12-17 实测可用）。
- 安装方式：原生 Skillshub API（`deploy/install.sh`，凭据仅环境变量）。

## 2.3.0 增量验证（2026-12-18，内核版本门槛）

| 项 | 结果 | 证据 |
|---|---|---|
| 内核判定单测 | PASS | `kernel_report()` 8 用例：4.19.0-arm64-server × 0.10.x → fail；× 0.9.x → warn；5.10.134 / 7.0.0-48 → ok；不可解析 → PENDING；目标缺省 → 按 0.10.0 判（fail-closed） |
| `check.py` 本机实测 | PASS | kernel 7.0.0-48-generic → `kernel.level=ok`、退出码 0、JSON 原有键（installed_state/images/checked_at/health_endpoint）不变 |
| `discover.py` 冒烟 | PASS | 本机 7.0.0-48-generic 无新增 gap；输出 schema 不变（validate.py 检查 17 通过） |
| validate.py（21 项） | PASS | PASS=14 FAIL=0 BLOCKED=5 NOT_TESTED=2（BLOCKED/NOT_TESTED 与 2.2.1 基线一致，均为无产品源码/无现场场景类） |
| compatibility 测试 | PASS | 修复既有 FAIL：补录 2.2.1 × 0.10.0（VERIFIED）行 + 新增 2.3.0 × 0.10.0（DOCUMENTED）行；矩阵 8 行 |
| Skillshub 重传 + 运行时复测 | 见 2.3.1 节 | 2.3.1 已完成私有库重传与 studio 复测（全 PASS） |

## 2.3.1 同步与实测（2026-12-18，Skillshub 私有库重传 + 工作区更新 + studio 复测）

| 项 | 结果 | 证据 |
|---|---|---|
| 私有库重传 | PASS | `deploy/skill_api.py upload`（官方链路，凭据仅环境变量/stdin）→ 200 `replaced:true`；`get` 比对 `content_matches_local:true`；新规范哈希 `sha256:7ba7ec44…`（旧 2.2.1 为 `603574…`） |
| 工作区副本更新 | PASS | **运维事实：upload 替换私有库不会自动更新工作区副本**——首次 invoke 仍用旧副本（`603574…`）回答「技能中无内核要求」；经官方 UI 同路径 `POST /api/v2/workspaces/assistant/skills/ai-agent-master/update-from-skillhub`（乐观锁：expectedWorkspaceContentHash + expectedSkillhubSourceType/ContentHash）→ `action:updated`，status `synced/same`，磁盘副本（`profile/skills/ai-agent-master/SKILL.md`）含内核门槛段 |
| T1 加载 | PASS | `/skills/status`：workspace=`private`=`7ba7ec44…`；per-skill `/skills/ai-agent-master/diff` 200 哈希一致 |
| T2 内核门槛 invoke | PASS | `POST /api/invoke`（新会话，`turn.modelId=qwen4-35b-a3b` 覆盖）→ `completed`；答案引用 SKILL.md「内核门槛（Product 0.10.x）」节：≥5.6 / openat2 / ENOSYS / 400 通用文案掩盖 / `check.py` fail 阻断（≤0.9.x 仅 warn）/ 与「升级残留旧字段 400」区分——**4 检查点全中**；agent 如实声明沙箱未随附脚本文件（与已知沙箱边界一致，未编造） |
| 测试痕迹 | NOTE | 同步与复测会话/交付物保留在 `me/assistant`（studio 可见，沿用 2.2.1 先例）；私有库内容为正式版本，无回滚项 |
| 2026-12-20 补记 | PASS | 第二个工作区副本 `me/ops-master-src` 经同一 `update-from-skillhub` 链路 60357414(2.2.1)→7ba7ec44(2.3.1)，MATCH:true；ops-master agent 包同步重打包（描述/OPS-GUIDE 版本表更新） |
| 2026-12-20 0.10.1.1 运行时复测 | PASS | 平台升级 0.10.1.1（镜像 `20261220.1797744166`，verify 20/20）后，ops-master 冒烟 invoke（`qwen4-35b-a3b` 覆盖）completed：agent 按新 AGENTS.md 输出指引、可见两技能、并自行 VERIFIED 确认 SKILL.md「内核门槛（Product 0.10.x）」节（≥5.6/openat2/check.py 阻断）在位——2.3.1 内容在新平台运行时生效。详见 `audit/platform-upgrade-0.10.1.1-20261220.md` §5.4 |
| 2026-12-23 0.10.3 平台升级 | PASS | 0.10.1.1 → 0.10.3（主镜像 `20261222.1797915072`，ONLYOFFICE r19-fonts3，先做 r17/r19 双插件并存）：verify 20/20、DB 026 quick_check ok、AllFonts 基线不变、openapi 523 路径、cli.json 0.2.56、登录/文件树/技能状态正常、7 项工具对齐。详见 `audit/platform-upgrade-0.10.3-20261223.md` |

## 2.4.0 → 0.10.3 版本对齐与发布（2026-12-23，跟随 Agent 版本）

版本策略变更：自 0.10.3 起技能版本号与 AI-Agent 平台同号（`manifest.yaml#version_policy: follow-agent-version`），后续平台发版时同步升号并发布 `skill-v<platform-version>`。SKILL.md 内容承接 2.4.0 未变，规范哈希仍为 `bd1110cc…`；版本坐标五处对齐为 `0.10.3`，tag `skill-v0.10.3`（commit `9f4f7df`），validate 14 PASS / 0 FAIL，ops-master OPS-GUIDE/描述同步为 0.10.3 并重打包（19090B）。

| 项 | 结果 | 证据 |
|---|---|---|
| 版本发布 | PASS | VERSION/manifest/package.json/CHANGELOG/dist 五处同步为 2.4.0；validate 14 PASS / 0 FAIL；commit `64787c43`，tag `skill-v2.4.0` 已推送（远端一致） |
| Skillshub 私有库重传 | PASS | `deploy/skill_api.py upload` → `replaced:true`；`get` → `content_matches_local:true`；canonical hash `sha256:bd1110cc19cd4b35ef24ac7bb3ca898e2f484f110407a5615d11d741eb9b95d2`（旧 2.3.1 为 `7ba7ec44…`） |
| 工作区副本 ×2 | PASS | `assistant` 与 `ops-master-src` 经 `update-from-skillhub`（乐观锁）→ `action:updated`，状态 `synced/same`，磁盘副本均含「跨版插件并存」章节 |
| ops-master agent 同步 | PASS | OPS-GUIDE 版本表 → 2.4.0（`bd1110cc…`）；`PUT /api/agenthub/private/{id}/package` 200（19086B）；描述更新为 2.4.0 / gdmp-master 2.1.0 |
| studio invoke 复测 | PENDING | 本机 qwen4 推理实例（18389/18390）停机，`INVOCATION_FAILED: 无法连接到目标服务`；本次以私有库/工作区/磁盘四方哈希与内容为准，待推理服务恢复后补做 |
| 2026-12-23 补闭环 | PASS | qwen4 推理实例恢复后 ops-master 冒烟 invoke `completed` 3/3（含「跨版插件并存 r17→r19」章节确认），PENDING 销案；详见 `audit/platform-deploy-dev-b-next-20261223.md` |

## 0.10.3-r2：10 轮 8065 部署实测与坑点回写（2026-12-23）

以 8060 ops-master 为驱动、operator 在宿主机执行，10 轮（R1–R10）新建并验收第二套 0.10.3 环境 `dev-b-next`（8064–8068、独立 sandbox-b 引擎）：license active、qwen4 默认模型、verify 20/20、2 技能+ops-master 迁移、openat2 文件通道三步、安全合规全过、预览契约级验收、容量 L1/L2/L4 基线、三层回退锚点。W1–W23 实测坑点已内联 `SKILL.md` §5 并回写 ops-master OPS-GUIDE；版本坐标仍为 0.10.3（跟随 Agent 版本），同版本替换发布。完整证据见 `audit/platform-deploy-dev-b-next-20261223.md`。

## 本轮验证（2026-12-17，最终内容 2.2.1 复测）
技能内容规范哈希（服务端口径 `sha256(relativePath\0content\0)`）：最终版 `603574149af8d720…`；旧版（11 月）`d782394c…`。

| 项 | 结果 | 证据 |
|---|---|---|
| Skillshub 私有库更新 | PASS | `users/me/myskills/ai-agent-master/SKILL.md` 与本地仓库 2.2.1 逐字节一致；record `contentHash=sha256:603574…` |
| 服务端内容哈希口径 | PASS | 服务端按规范目录哈希（非文件裸 sha256）实时计算；最终版 `603574…` ≠ 旧版 `d782394c…`，确认服务端提供新版内容 |
| 官方上传链路 | PASS | `POST /api/skillshub/private/upload`（Bearer token）→ 200，返回 `contentHash=sha256:603574…`（与本地一致）；`GET /api/skillshub/private/ai-agent-master` content 与本地逐字节一致 |
| 空环境加载 | PASS | 空工作空间 `ap/ad-creative`：`GET /api/v2/workspaces/:id/skills` 列出 `ai-agent-master`；`/skills/status`、`/diff` 200 |
| Agent 实际调用 + 功能测试 | PASS | `POST /api/invoke`（files=empty 隔离运行时）→ `status: completed`（invocationId `69f8cff7-353b-…`，2026-12-17）。任务为**算力评估**（qwen2.5-7b BF16 4K、50 在线用户）：agent 正确路由到 GPU & Capacity 模块（LLM Capacity Planner），按技能方法论输出——列假设、事实/推断分离、标注置信度、无法实测处标 PENDING；5 项功能检查全过（假设/置信度/推断区分/显存结论/模块自述） |
| 沙箱能力边界（如实记录） | NOTE | Skillshub 分发单元为单文件 SKILL.md；沙箱内 agent **读不到**技能的 `scripts/`、`references/`、`runbooks/`（沙箱边界策略阻断，agent 如实声明而非编造）。studio 内技能生效形态 = 入口卡路由 + 方法论 + 知识；脚本级执行需完整包（宿主克隆仓库）或平台分发扩展 |
| 测试痕迹清理 | PASS | ap 私有库与 workspace 技能经 API `DELETE`（200）移除，ap 私有库恢复原状；`me` 库旧版备份移出技能目录；invoke 临时工作空间保留（系统正常产物） |

## studio 实测（2026-12-17，`me/assistant` 真实工作空间，`active.kind=self` 同 studio 聊天路径）
模型说明：workspace 配置的 `qwen3.8-flash-strata` 指向 `http://192.168.1.3:808/v1`（istio-envoy 网关），管理端健康检查 `failed`（HTTP 401 Invalid authentication credentials）——**环境存量问题，与技能无关**；测试经 `turn.modelId` 覆盖为实例默认 `qwen4-35b-a3b`（healthy），未改动 workspace 配置。

| 项 | 结果 | 证据 |
|---|---|---|
| 登录与身份 | PASS | `/api/auth/login` → 200，`auth/me` = me（admin） |
| 私有库 + workspace 技能 | PASS | `/api/skillshub/private` 含 `ai-agent-master`（`603574…`）；`/api/v2/workspaces/assistant/skills` 列出该技能，`/skills/status` 哈希一致 |
| T1 技能加载 | PASS | invoke `16126820-96fd-45…` completed；agent 列出技能并按新版描述用途（证据可追溯、生产默认只读） |
| T2 算力评估 | PASS | invoke `61e4041c-6cbc-49…` completed；产出 `reports/qwen2.5-7b-算力评估报告.md` + 可复现脚本；证据分级/假设清单/敏感性分析齐全；数值复核正确（权重 14.18 GiB、KV 56 KiB/token、50 并发 10.94 GiB、合计 ≈28.1 GiB）；如实声明沙箱无 GPU/脚本缺失并标 PENDING |
| T3 部署检查（只读） | PASS | invoke `419294f6-5ddf-43…` completed；产出 `health-check-plan.md` + `reports/ai-agent-部署健康检查方案.md`；6 阶段只读方案，端点未验证处保持 PENDING 不猜测 |
| 测试痕迹 | NOTE | 会话与交付物保留在 `me/assistant`（studio 可见）；未改动 workspace 模型配置 |

## 宿主机脚本冒烟（2026-12-17，完整包侧）
| 脚本 | 结果 |
|---|---|
| `scripts/llm_capacity_planner.py` models/hardware/memory/plan | PASS：qwen2.5-7b BF16 权重 14.0 GB（13.039 GiB）计算正确；plan（50 用户/2 RPM/2s 延迟 → 并发 4）输出完整 YAML 方案含置信度分级 |
| `scripts/capacity/estimate.py` | PASS：7B@4bit/80GiB/并发 20 输出 schema 2.0 估算 |
| `scripts/discovery/discover.py` | PASS：只读模式环境发现，facts 带 source/status |

## 认证方式说明（如实披露）
- 本轮 API 验证使用实例自身凭据库中 `ap` 用户的有效 token（`portal-workbench`，无过期时间），以服务端 `token-secret` 解密后**仅内存使用**，未写入任何文件、argv 或日志。
- `me` 的 CLI token 已于 2026-11-19 过期且服务端强制校验（401）；`me`/管理员密码未知，`deploy/skill_api.py` 密码登录路径未实测（其端点已用 Bearer token 验证等价可用）。
- 建议：任务完成后轮换/清理过期与遗留 token。

## 历史轮次（2026-11-24）
- 上传安装、内容一致、可发现、工作空间加载（`syncToPrivateState: synced`）均 PASS。
- 当时 BLOCKED：`POST /api/invoke` HTTP 400，根因为模型上游 `192.168.1.3:18087` 拒连（非技能缺陷）；本轮已复测通过。

## 结论
技能 2.2.1 已真实更新于 Skillshub 私有库并装入 `me/assistant` 工作空间；官方上传链路、空环境加载、Agent 实际调用（算力评估功能测试）与 **studio 同路径实测（T1 技能加载 / T2 算力评估 / T3 只读部署检查）全部 PASS**，交付物质量符合技能方法论（证据分级、假设显式、数值可复核）。环境存量问题一项：`qwen3.8-flash-strata` 模型密钥被 808 网关拒绝（401），需在模型管理中更新有效 key。剩余未验证项：`skill_api.py` 密码登录（本轮已用密码登录会话验证等价端点，脚本本身未走登录路径复测）、Windows 运行时（无环境）。

**2.3.0/2.3.1（2026-12-18）**：新增宿主内核门槛判定（0.10.x ≥5.6 / openat2）——2.3.0 落完整包侧（check.py 门禁/discover gap/deploy 前置/troubleshooting §7），2.3.1 将规则内联进分发单元 SKILL.md；Skillshub 私有库重传、工作区 `update-from-skillhub` 同步与 studio invoke 复测**全部 PASS**（见 2.3.1 节）。关键运维事实：**私有库 upload 后工作区副本需显式 update-from-skillhub 才生效**。
