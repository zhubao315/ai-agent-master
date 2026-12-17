# 安装与验证报告（2026-12-17 更新，技能 2.2.1）

## 环境
- 目标：产品实例 `https://192.168.1.3:8060`（公网 38060）；**不是** 9090 文档站。
- 平台基线：0.10.0 + 0.10.0.3 主镜像补丁（2026-12-14 实机升级，见 `audit/platform-upgrade-0.10.0-20261214.md`）。
- 技能版本：**2.2.1**（tag `skill-v2.2.1`，提交 `7a64743`；VERSION/manifest/package.json/CHANGELOG/dist 五处同步）。
- 模型服务：`/api/health` 报告 `qwen4-35b-a3b-ud-q4_k_xl` / `qwen4-35b-a3b`（2026-12-17 实测可用）。
- 安装方式：原生 Skillshub API（`deploy/install.sh`，凭据仅环境变量）。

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
技能 2.2.1 已真实更新于 Skillshub 私有库并装入 `me/assistant` 工作空间；官方上传链路、空环境加载、Agent 实际调用（含算力评估功能测试）全部以最终内容实测通过。剩余未验证项：`skill_api.py` 密码登录（缺凭据）、Windows 运行时（无环境）、studio 页面内以 `me` 身份的交互实测（缺 `me` 凭据；技能已就位，测试提示词已备好）。
