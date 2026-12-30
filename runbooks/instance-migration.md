# 跨实例数据迁移（实例 A → 实例 B，按单元搬运）

## 1 适用版本

- Product 0.10.x（0.10.1–0.10.3 已验证；0.10.3 双实例实测：源 8060 / 目标 8065）。
- 源与目标版本关系：**目标 ≥ 源**；数据库 schema 以目标迁移为准（026 为当前最新）。
- 整实例 `restore` 仅用于**恢复**，不得用于把一套实例并入另一套运行中的实例。

## 2 操作环境

- 主 Docker 引擎（default）；目标实例可共享主引擎但必须有**独立 sandbox 引擎**与独立数据根。
- 操作者：部署管理员（目标实例写权限）；源实例默认只读。
- 凭据：仅经环境变量或 stdin；禁止进入 argv、日志、文档或聊天记录。

## 3 风险等级

- 源实例：**LOW**（只读导出）。
- 目标实例：**MEDIUM**（写入；可逆——删除目标侧导入物或从目标备份恢复）。
- 红线：不覆盖目标 `deploymentId`；不恢复源完整备份到目标；不复制含明文 token 的配置。
- 流程要求：目标侧写操作需**审批**（迁移范围与批次确认）、迁移前必须**备份**目标、每批先 **dry-run** 预演（只读探测 + 清单 diff）再执行。

## 4 前置条件

- 目标实例 `ai-agent-deploy verify --scope all` 通过、license active、默认模型可用。
- 目标已备份：`ai-agent-deploy backup --full-backup --config <目标 CFG>`（保留 `backup.json` 镜像锚点）。
- 源实例活动 Turn / 异步任务 / 文档编辑连接均为 0。
- 介质与版本核对：源与目标的维护 CLI、平台基础版本已知；跨库升级先按升级指南完成。
- 凭据准备（不进文件）：`me` 密码、模型 token（如需要）、License 授权码（文件式，600 权限）。

## 5 需要检查的信息（迁移单元矩阵）

| 单元 | 源侧导出 | 目标侧导入 | 不变量 / 判据 |
|---|---|---|---|
| Agent 环境包 | `GET /api/agenthub/me/{agentId}/download`（zip） | `POST /api/agenthub/upload`（body=zip，`?name=` query） | 目标 201 返回新 `agentId`；跨实例导出仅 `agent.json`（agentId 重写）与 `environment.delta.tar` 允许差异；`sizeBytes`=清单大小非 zip 字节 |
| 技能 | `GET /api/skillshub/private/{name}/download`（完整包 zip） | `POST /api/skillshub/private/upload` **multipart（file 字段=zip）** → `POST /api/v2/workspaces/{ws}/skills/install` body `{sourceType:'private',sourceSkill}`（公开来源技能用 `sourceType:'public'`） | 规范哈希一致；`content_matches_local=true`；`update-from-skillhub` 用乐观锁字段（两条路径 body 不可互套）；状态 `same`；**JSON `{content}` 单文件上传会把多文件技能降级成单文件——必须 multipart ZIP** |
| 工作空间文件 | `GET .../files/tree`、`GET .../files/content?path=`、`GET .../files/download`（归档） | `PUT .../files/content` `{path,content}`、`PUT .../files/archive`（解包） | 逐字节一致；删除 `DELETE .../files?path=` 必须 query + 空 JSON body `{}` 双给 |
| 模型配置 | `GET /api/admin/models`（token 不打印） | `POST /api/admin/models`（camelCase：`id`、`apiStyle` 必填）→ `PUT /api/admin/models/default` `{modelId}` | `/api/health`.model 回显 `aiModel` 而非 `id`；token 由操作者重新输入 |
| License | 源 `runtime/license/registration-code`（600） | 目标同路径 `install -m 600` + 重启 | machineCode 宿主级绑定；`/api/license/status` active；商务条款单独确认 |
| 用户/全局设置 | 完整备份 | **不迁移** | 仅整实例恢复；不得合并 |

## 6 具体操作

1. **基线**：两实例 `/api/health`、`/api/license/status`、openapi 路径数、工作空间/技能/Agent 清单各存一份（目标为零基线时更直观）。
2. **目标准备**：verify 全过 → full-backup → 记录默认模型与工具数；迁移范围与批次经**审批**。
3. **dry-run 预演**（每批执行前）：只读导出源清单 + 目标清单 diff，估算体积与冲突；冲突项（同名不同哈希）先裁决。
4. **分批顺序**（可中断、可逐批验收）：技能 → Agent 包 → 工作空间文件 → 模型配置 → License（目标未激活时最先做）。
5. **每批后验收**：哈希/状态一致 + 一次最小 invoke（新实例须先建 workspace，body 带 `workspaceRuntime:{source:{workspaceId},active:{kind:'self'}}`）。
6. **全量回归**：`verify --scope all`、`PRAGMA quick_check`、工具数、技能状态。

## 7 实际命令

```bash
# 凭据仅 stdin / 环境变量；<A> / <B> 为源/目标
# 1) 目标基线
DOCKER_CONTEXT=default ai-agent-deploy verify --config <B>/config/deployment.env --scope all --json
DOCKER_CONTEXT=default ai-agent-deploy backup --full-backup --config <B>/config/deployment.env --json

# 2) 技能（源上传 → 目标安装）
AI_AGENT_BASE_URL=https://<A> AI_AGENT_USER=me AI_AGENT_PASSWORD="$(cat)" \
  python3 deploy/skill_api.py upload SKILL.md
# 目标：POST /api/v2/workspaces/<ws>/skills/install  {"sourceType":"private","sourceSkill":"<name>"}

# 3) Agent 包（下载/上传均由脚本完成，zip 不落聊天）
# GET /api/agenthub/me/<agentId>/download > /tmp/agent.zip
# POST /api/agenthub/upload?name=<name>  Content-Type: application/zip  --data-binary @/tmp/agent.zip

# 4) 工作空间文件
# GET .../files/tree?path=.&depth=1 → GET .../files/content?path=<f> → PUT 到目标 .../files/content

# 5) 模型
# POST /api/admin/models  {"id":"<id>","aiProvider":"...","apiStyle":"openai-compatible","aiModel":"...","baseUrl":"...","token":"<重输>","isDefault":true}
# PUT /api/admin/models/default  {"modelId":"<id>"}

# 6) License（目标）：install -m 600 <源>/runtime/license/registration-code <目标>/runtime/license/registration-code
#    docker restart <目标 server> → curl -k https://<B>/api/license/status
```

## 8 预期结果

- 目标私有技能/Agent/工作空间清单与源一致（Agent 的 agentId 为新值，映射登记）。
- 目标 `/api/health`：license active、model 为迁移后的默认模型。
- 源实例零变更（容器 StartedAt、容器 ID、业务清单与迁移前一致）。

## 9 验收标准

- 各单元哈希一致：私有库 canonical sha256、工作区 `workspaceContentHash == preferredSkillhub.contentHash`（state `same`）、文件逐字节一致。
- 至少一次 invoke `completed`，回答命中迁移内容的某个知识点。
- 目标 `verify --scope all` 全过；`PRAGMA quick_check` ok。
- 无凭据出现在任何回贴/日志/文件（检索关键字命中 0）。

## 10 失败处理

- 401/403：停该项，核对凭据与 license 状态，不重试猜测。
- 400：按报错文本校正字段 ≤2 次；仍失败则附原文停止。
- 哈希不一致：不覆盖，回贴差异明细（文件/条目级）。
- 目标健康异常：停迁移，按回滚步骤恢复目标，源不受影响。
- 事件线（任一触发即停并升级）：管理路由匿名可达、明文凭据出现、目标数据损坏。

### 实测坑点（2026-12-23 8060→8065 全量迁移）

| 坑 | 现象 | 正确处理 |
|---|---|---|
| 技能 JSON 单文件上传 | 上传 200 但多文件技能降级（download 包变小，规范哈希不同） | 用 multipart ZIP（`file` 字段）上传完整包 |
| `files/extract` 带 `renameOnConflict` | 400 通用文案 | 该字段不支持；默认即自动改名，省略 |
| `files/upload` 的 filename 带子目录 | 200 但只落根目录 basename | 先 `POST files/directory` 建目录，再 `PATCH files/move {oldPath,newPath}` |
| 同名文件（如多个 index.html） | 根文件被最后一次 move 带走 | 迁移顺序：先子目录文件、后根文件 |
| 单文件 base64 超大（约 30–50MB 起） | 连接被重置（body 超限） | 大文件直接拷入目标 `filesRoot`（文件面即文件系统，终态等价），完成后全树核对 |
| `/api/v2/workspaces` 响应键 | 不是 `workspaces` | 键为 `items` |
| 公开库已下架的技能 | `install` public 404 | 从源工作区已装文件 `profile/skills/<name>/SKILL.md` 取内容 → 上传目标私有库 → 按 private 安装 |
| 工作区技能镜像 | 只迁私有库不够 | 逐工作区查 `skills/status`，按来源类型（private/public）分别 install |
| 跨版本 Agent 包导入 | 0.10.4.1 导出的 `agent.json` 含 `maintainerUserId`/`activeVersionId`/`activeAuthorUserId`，0.10.1 目标 `POST /api/agenthub/upload` 报「不支持的字段」 | 向低版本迁移时从 zip 的 `agent.json` 剥除这三个新增字段（保留 `image`、`environment` 等必填项）后再导入；同名 Agent 冲突需先 `DELETE /api/agenthub/private/{agentId}`（空 JSON body `{}`） |

## 11 回滚步骤

- 目标侧：删除本批导入物（技能 `skills/{name}` DELETE、Agent 按登录映射的 agentId 删除、文件按 W12 双给契约删除）；或 `ai-agent-deploy restore <full-backup 目录> --config <目标>`（核对 image-root）。
- 源侧：无需回滚（全程只读）；若误写，按源完整备份恢复并审计。
- 模型/License：恢复目标原配置（改前值有记录）；License 文件移除后重启。

## 12 操作记录

记录：源/目标 deploymentId 与地址、批次与单元清单、每批哈希与验收输出、agentId 映射、凭据来源（仅说明渠道，不含值）、失败与处理、回滚点位置。审计归档到 `<目标数据根>/backups/` 或交付报告。
