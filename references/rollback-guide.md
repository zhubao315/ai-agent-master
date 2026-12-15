# 回滚指南

> **证据状态**：已验证（2026-12-14 本地 0.9.3 → 0.10.0/0.10.0.3 升级中，工具自动保存停服 SQLite 快照并迁移 021 → 022，见 `audit/platform-upgrade-0.10.0-20261214.md`）｜代码推导（随包文档 `config/upgrade` 各节回退步骤、`manual-upgrade`、`backup-restore` 口径）｜待确认（现场旧镜像归档与操作号留存）｜不适用（源码级回滚——无源码仓库）。
>
> 生产只读默认；回滚需审批、先备份（含数据库快照）、先 dry-run 预演。核心原则：**升级时留什么，回滚时用什么**；镜像回退与数据库回退分离；不得默认换回旧镜像就等于数据回退。

## 1. 回滚前置（已验证 / 代码推导）

- 升级前必须记录：旧主镜像 / ONLYOFFICE 镜像归档与操作号、数据库迁移版本、活动任务、`installed-state.json` 的 `target`（composeFiles / env / project name）、共用镜像的侧车（docx-rewriter）。
- 0.10.0 路径**有真实迁移** `021_async_invocation_actor` → `022_workspace_project_registry`：主镜像 / ONLYOFFICE 的镜像回退**不会**撤销 022；回退到 0.9.x 必须停写并恢复升级前 SQLite 快照（会舍弃快照后写入）。
- 历史 0.9.2(.x) ↔ 0.9.3 均为 021，**无新迁移**，镜像回退不需要 SQLite 回退；更早 0.9.0→0.9.1（020→021）、0.8.8→0.9.0（019→020）等历史路径须按对应快照处理。

## 2. 0.10.0 标准回滚（已验证路径的逆操作）

**两个服务各自单独回退**（主镜像与 ONLYOFFICE 互不牵连）：

```bash
# 用本次各自的旧镜像归档，配同一组 Compose / ENV
DOCKER_CONTEXT=default ai-agent-image rollback \
  --image <该服务旧镜像归档> \
  --project-name <项目名> --project-directory <实例根> \
  --compose-file <原顺序全部 compose> --env-file <原 env>
```

- 主镜像回退不影响 ONLYOFFICE，反之亦然；验收后分别清理本次传输介质。
- 若目标为 0.9.x：停写 → 恢复 `.ai-agent-image/<project>/<operationId>/ai-agent.sqlite` → 把 `installed-state.json` 的 `productVersion` 改回 `0.9.3`；否则旧程序读不了 022 库。
- 只换回旧镜像**不能**撤销工具、共享软件、名称转换与数据库变更；相关变更需按对应迁移记录分别恢复。
- 0.7.2 之前单引擎/旧布局没有一键回滚，按 `manual-upgrade` 的新旧实例切换思路处理：新实例验收失败时切回旧实例端口。

## 3. 数据库回滚（代码推导）

- 工具：`ai-agent-deploy restore <备份目录> --image-root <镜像目录> --config <file>`（**全量替换、不合并**）。
- 恢复演练在**无业务写入**的实例进行；恢复后核对项目与配置。
- 迁移库不能直接交回旧程序（022 → 0.9.3 不可行；历史 018/019 迁移后的库同样不能给更旧程序）。
- **不要用早期全量备份覆盖升级后的业务写入**；回退窗口结束后按空间规则清理临时快照。

## 4. 技能 / 工具回退（代码推导）

- 技能：删除本次安装的私有技能 `DELETE /api/skillshub/private/{skillName}`（实测可用）；公共技能治理只影响公共空间，不删用户私有副本。
- 工具 ZIP：按镜像内维护入口逐项 `remove` / `update <name> <zip>`；先镜像后 ZIP 的顺序在回退时同样要对齐，否则被覆盖。
- `webServer → publishUrl` 改名须与 ZIP / Agent 包一起回退；只回退镜像不能撤销改名。
- MCP：0.8.8 起为原生配置，旧 `mcp.zip` 不随包；回退旧版时按对应版本文档恢复配置。

## 5. 验收与风险

- 回滚后核对：四服务健康、`/api/health` 200、License、项目 / 模型 / Workspace / 私有文件保留、字体与工具正常、预览与 Office 编辑可用；数据库版本与 `productVersion` 一致。
- 记录回滚原因、时间点、影响面与残余不确定性；经验收后更新 `references/environment-baseline.md`。
- 风险 R5：`/data` 可能高占用，回滚介质 / 快照需空间，先查余量。
- 风险 R2：无源码仓库，不涉及代码回滚；不要声称完成源码级回退。
