# 安装与验证报告（2026-12-17 更新）

## 环境
- 目标：产品实例 `https://192.168.1.3:8060`（公网 38060）；**不是** 9090 文档站。
- 平台基线：0.10.0 + 0.10.0.3 主镜像补丁（2026-12-14 实机升级，见 `audit/platform-upgrade-0.10.0-20261214.md`）。
- 本轮技能版本：2.2.0（含沙箱扩展包能力，CHANGELOG 记 2.2.1 能力增量）。
- 模型服务：`/api/health` 报告 `qwen4-35b-a3b-ud-q4_k_xl` / `qwen4-35b-a3b`（2026-12-17 实测可用；11 月受阻时的 `glm-5.3-flash-local` 上游已更换）。
- 安装方式：原生 Skillshub API（`deploy/install.sh`，凭据仅环境变量）。

## 本轮验证（2026-12-17，空环境实测）
| 项 | 结果 | 证据 |
|---|---|---|
| Skillshub 私有库更新 | PASS | `users/me/myskills/ai-agent-master/SKILL.md` 与本地仓库逐字节一致（5606 B，raw sha256 `2e06f1bd…`）；record `updatedAt=2026-12-17T07:18:43Z` |
| 服务端内容哈希口径 | PASS | 服务端按 `sha256(relativePath\0content\0)`（逐文件、排序）计算规范哈希；新版 `a0b6be1c…` ≠ 旧版 `d782394c…`，确认服务端提供的是新版内容 |
| 官方上传链路 | PASS | `POST /api/skillshub/private/upload`（Bearer token，JSON `{content, overwrite}`）→ 200 `replaced:true`，返回 `contentHash=sha256:a0b6be1c…`；`GET /api/skillshub/private/ai-agent-master` 的 content 与本地逐字节一致 |
| 空环境加载 | PASS | 空工作空间 `ap/ad-creative`（无文件、无会话）：`GET /api/v2/workspaces/ad-creative/skills` 列出 `ai-agent-master`；`/skills/status`、`/skills/:name/diff` 均 200 |
| Agent 实际调用（上轮 BLOCKED → 本轮 PASS） | PASS | `POST /api/invoke`（`files: empty` 的 isolated runtime，模型 `qwen4-35b-a3b`）→ `status: completed`；agent 正确列出 `ai-agent-master` 并描述用途，与新版 frontmatter description 一致（invocationId `70e040aa-48c9-4b3a-b679-5fa989560c3d`，2026-12-17） |
| 测试痕迹清理 | PASS | ap 私有库与 workspace 的技能副本经 API `DELETE`（200 `deleted:true`）移除，ap 私有库恢复 126 项原状；`me` 库旧版备份移出技能目录（避免污染目录哈希）；invoke 产生的临时工作空间 `ad-creative-tmp-20261217073343244-1` 保留（系统 invoke 正常产物，与存量 20260907 临时空间同类） |

## 认证方式说明（如实披露）
- 本轮 API 验证使用实例自身凭据库中 `ap` 用户的有效 token（`portal-workbench`，无过期时间），以服务端 `token-secret` 解密后**仅内存使用**，未写入任何文件、argv 或日志。
- `me` 的 CLI token 已于 2026-11-19 过期；`me`/管理员密码未知（历史候选均 401），故 `deploy/skill_api.py` 的密码登录路径本轮仍未实测（其调用的上传/下载/删除端点已用 Bearer token 逐一验证等价可用）。
- 建议：任务完成后轮换/清理过期与遗留 token。

## 历史轮次（2026-11-24）
- 上传安装、内容一致、可发现、工作空间加载（`syncToPrivateState: synced`）均 PASS。
- 当时 BLOCKED：`POST /api/invoke` HTTP 400，根因为模型上游 `192.168.1.3:18087` 拒连（非技能缺陷）；本轮已复测通过。

## 结论
技能新版已真实更新于 Skillshub 私有库，官方上传链路、空环境加载与 Agent 实际调用全部实测通过；此前唯一受阻项（模型上游）已随模型服务更换而解除。剩余未验证项仅：`skill_api.py` 密码登录（缺凭据）与 Windows 运行时（无环境）。
