# 回退（应用镜像回退与数据库恢复分离）

> 证据：`audit/platform-upgrade-0.10.0-20261214.md`、`references/rollback-guide.md`。核心原则：**升级时留什么，回退时用什么**；0.10.0 有 021 → 022 的真实数据库迁移，**镜像回退绝不等于数据库回退**。回退需审批、先备份、先 dry-run，不得默认「换回旧镜像即可恢复」。

## 1 适用版本
- 由 0.10.0 / 0.10.0.3 回退到 0.9.3：主镜像 `20261210.1796932157-<arch>` → 0.9.3 主镜像 `20261121.1795273330-<arch>`（0.9.3 已纳入 0.9.2.1 补丁 `0c5831e3…`，不单独回退补丁）。
- ONLYOFFICE `9.4.0-session.16-r8-fonts3` → 现场需要的旧版（历史 0.9.3 为 `9.4.0-session.16-r5-fonts3`）。
- 数据库：0.10.0 为 `022_workspace_project_registry`，0.9.3 为 `021_async_invocation_actor`。**回退到 0.9.x 必须先停写并恢复本次升级前 SQLite 快照**，旧程序不能直接读 022 库。
- 平台基础：0.10.0 为 `20261210.standard.1`（24 项），0.9.3 为 `20261109.standard.2`（20 项）；主引擎镜像回退不会自动回退 Sandbox 软件卷。

## 2 操作环境
- 同宿主双引擎；只在主引擎执行镜像回退，Sandbox 引擎与平台基础按需单独处理。
- 项目名 / Compose / ENV 以现场 `installed-state.json` 的 `target` 为准，按原顺序传齐全部文件；主镜像与 ONLYOFFICE 各自单独一次 `rollback`。
- 回退到 0.9.x 需在停写窗口内操作；业务写入在此期间暂停。

## 3 风险等级
- **高**：数据库 021 ↔ 022 不可逆回退（恢复快照会舍弃快照后写入）、容器重建、备份空间（`/data` 可能高占用）。
- 只回退镜像而不迁移数据库，会导致旧程序无法启动或读库失败；必须把镜像、数据库、`productVersion` 三者一致回退。
- 无源码仓库，不涉及代码回滚（风险 R2）。

## 4 前置条件
- [ ] 审批、维护窗口、活动任务清零、当前状态与备份 manifest 核对。
- [ ] 本次升级保存的停服 SQLite 快照：`.ai-agent-image/<project>/<operationId>/ai-agent.sqlite`；两次 `last-operation.json` 与旧镜像归档可用。
- [ ] 当前 `status --json`、`installed-state.json` 的 `target`（composeFiles / env / project name）已记录。
- [ ] Sandbox 引擎中目标版本所需平台基础归档一致（回退到 0.9.3 需 20 项版本）。

## 5 需要检查的信息
- `DOCKER_CONTEXT=default ai-agent-deploy status --config "$INSTANCE_CONFIG" --json`（镜像、`state.productVersion`、`phase`、`pending`、四服务健康）。
- `schema_migrations` 最新记录（022 或 021）与 `PRAGMA quick_check`。
- `.ai-agent-image/<project>/<operationId>/` 下的 `last-operation.json` 与 `ai-agent.sqlite` 是否存在且可读。
- 双网 / 中文字体覆盖键与同步脚本路径是否已备份。

## 6 具体操作
1. 审批 + 备份 + dry-run 预演 → 2. 停写并记录状态 → 3. 主服务镜像单独回退 → 4. （如回 0.9.x）恢复升级前 SQLite 快照并把 `productVersion` 改回 `0.9.3` → 5. ONLYOFFICE 单独回退（如需）并保留数据 / 字体卷 → 6. 重跑双网重应用与字体同步 → 7. health-check 全探针验收 → 8. 登记台账。
- 两个服务**各自单独回退**（主镜像与 ONLYOFFICE 互不牵连）；只换回旧镜像**不能**撤销工具、共享软件、名称转换与数据库变更。
- 0.7.2 之前单引擎/旧布局没有一键回滚，按 `manual-upgrade` 的新旧实例切换思路处理：新实例验收失败时切回旧实例端口。

## 7 实际命令
```bash
# 1) 停写并记录当前状态
DOCKER_CONTEXT=default ai-agent-deploy status --config "$INSTANCE_CONFIG" --json
# 2) 主服务镜像回退（配同一组 Compose/ENV，先确认操作号与旧镜像归档）
DOCKER_CONTEXT=default ai-agent-image rollback --image <主服务旧镜像归档> \
  --project-name <项目名> --project-directory "$INSTANCE_ROOT" \
  --compose-file <原顺序全部 compose> --env-file <原 env> --service ai-agent
# 3) 数据库回退（如回到 0.9.x）：停写后恢复升级前 SQLite 快照，会舍弃快照后写入
DOCKER_CONTEXT=default ai-agent-deploy restore <升级前备份目录> --image-root <镜像目录> --config "$INSTANCE_CONFIG"
# 4) 同步实例状态版本
python3 -c "import json,pathlib;p=pathlib.Path('$INSTANCE_ROOT/installed-state.json');d=json.loads(p.read_text());d['productVersion']='0.9.3';p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')"
# 5) ONLYOFFICE 回退（如需）：单独一次 rollback --service onlyoffice，保留数据与字体卷
```
- 技能：`DELETE /api/skillshub/private/{skillName}` 仅删除私有副本；公共技能治理不影响用户私有副本。工具 ZIP 按镜像内维护入口逐项 `remove` / `update <name> <zip>`。
- `webServer → publishUrl` 改名须与 ZIP / Agent 包一起回退；MCP 0.8.8 起为原生配置，旧 `mcp.zip` 不随包。

## 8 预期结果
- 镜像、数据库版本、`installed-state.json#productVersion` 三者一致（回到 0.9.3 时分别为 021、`0.9.3`、0.9.3 主镜像）。
- 四服务 running；`ai-agent` / `onlyoffice` / `quse-gateway` healthy；双网路由与字体同步恢复。
- 项目 / Agent / Workspace / 私有文件与工具保留；无残留 pending 操作。

## 9 验收标准
- [ ] 四服务健康、`/api/health` 200、License、项目 / 模型 / Workspace / 私有文件保留、字体与工具正常、预览与 Office 编辑可用。
- [ ] 数据库版本与 `productVersion` 一致；`quick_check = ok`。
- [ ] 回滚原因、时间点、影响面与残余不确定性已登记；经验收后更新 `references/environment-baseline.md`。

## 10 失败处理
| 现象 | 处置 |
|---|---|
| 旧程序启动失败 / 读库报错 | 022 不能直接给 0.9.x：先恢复 021 停服快照，再回退镜像 |
| 回退到 0.9.1 及更早但未恢复 SQLite | 按备份通道恢复升级前快照；会舍弃快照后写入，须审批 |
| `finish the pending operation with the same image combination` | 用同一份介质/组合跑完 pending，不换参数 |
| 双网 / 字体异常 | 重跑 `reapply-docx-dualnet.sh` 与字体同步脚本 |
| 回退失败需重做升级 | 使用本次保留的 0.10.0.3 镜像归档与原参数集按 `upgrade.md` 两步重新 apply |
| 空间不足（R5） | 先清理临时介质 / 旧快照，禁止删业务数据 |

## 11 回滚步骤
- 两个服务**各自单独回退**：`ai-agent-image rollback --image <该服务旧镜像归档>` 配同一组 Compose / ENV；主镜像回退不影响 ONLYOFFICE，反之亦然。
- **镜像回退 ≠ 数据库回退**：0.10.0 已把 021 迁移到 022，旧程序不能读 022 库。回退到 0.9.x 必须**先停写**，恢复本次升级前 SQLite 快照（工具保存在 `.ai-agent-image/<project>/<operationId>/ai-agent.sqlite`），再把 `installed-state.json` 的 `productVersion` 改回 `0.9.3`。此操作会舍弃快照后写入，须审批。
- 回退后重跑双网重应用与字体同步，并执行 `health-check.md` 全部探针。

## 12 操作记录
| 时间 | 目标→回退版本 | 备份/快照目录 | 镜像回退 | DB 回退 | 验收 | 审批人 |
|---|---|---|---|---|---|---|
| | | | | | | |
