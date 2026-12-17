# 沙箱扩展包启用与老容器补装

> 证据：`references/shared-software.md`、`https://zhubao315.github.io/ai-agent-master/deploy-ops/config/sandbox/python-pptx/`、`https://zhubao315.github.io/ai-agent-master/deploy-ops/config/sandbox/custom-packages/`（在线文档）。包与配置变更属变更操作，须审批；生产默认只读。

## 1 适用版本
- Product 0.9.x / v0.10.0；平台基础 `20261023.frontend-runtime.1`（现场）或更新。
- 现场实例 `dev-a-next`，Sandbox context `ai-agent-sandbox`，软件卷 `ai-agent-dev-a-next-software-data`。

## 2 操作环境
- 软件卷（Sandbox 引擎 data-root）：`/var/lib/docker/volumes/ai-agent-dev-a-next-software-data/_data`。
- 主服务配置：`/data/ai-agent-next/runtime/admin-resources/sandbox/workspace-profiles.json`。
- 对象：`software/objects/<objectId>/payload/`，python-pptx 的 objectId 从 `catalog.json` 查得（现场 `78fbb727…`）。

## 3 风险等级
- **中**：改 Profile 影响后续所有新容器；原地补装写入容器可写层，删除容器后失效；重建容器会丢可写层私有安装。

## 4 前置条件
- 审批 + 维护窗口；备份 `workspace-profiles.json`；确认无运行中的任务（重启主服务前）。
- 站点权威文档已读：`https://zhubao315.github.io/ai-agent-master/deploy-ops/config/sandbox/python-pptx/`（含离线步骤与老容器排障）。

## 5 需要检查的信息
- `catalog.json` 是否有 `python.python-pptx`（判断走启用还是发布）。
- Profile 的 `software` 是否含 `python.python-pptx`。
- 老容器是否缺包：`exec python3 -c "import pptx"`，以及 `inspect` 看挂载路径。

## 6 具体操作
1. 判定：有 catalog 条目 → 启用路径；无 → 从零发布路径。
2. 启用：页面勾选或改 JSON，重启主服务；老容器按 6.1 处理。
3. 验收：新容器与老容器分别 `import pptx` 返回 1.0.2。

### 6.1 老容器原地补装（不重建、不丢数据）

```bash
OBJ=/var/lib/docker/volumes/ai-agent-dev-a-next-software-data/_data/software/objects/<objectId>/payload
docker --context ai-agent-sandbox cp "$OBJ/." <容器名>:/opt/python/lib/python3.12/site-packages/
docker --context ai-agent-sandbox exec <容器名> python3 -c "import pptx; print(pptx.__version__)"
```

批量（先过滤已有挂载/已装的容器，只补缺的；处理完把容器停回原状态）：

```bash
for c in $(docker --context ai-agent-sandbox ps -a --format '{{.Names}}' | grep -v 'system-'); do
  docker --context ai-agent-sandbox inspect -f '{{range .Mounts}}{{.Destination}} {{end}}' "$c" | grep -q python-pptx && continue
  docker --context ai-agent-sandbox start "$c" >/dev/null 2>&1 || continue
  docker --context ai-agent-sandbox exec "$c" python3 -c 'import pptx' >/dev/null 2>&1 && { docker --context ai-agent-sandbox stop "$c" >/dev/null 2>&1; continue; }
  docker --context ai-agent-sandbox cp "$OBJ/." "$c:/opt/python/lib/python3.12/site-packages/" >/dev/null 2>&1
  docker --context ai-agent-sandbox exec "$c" python3 -c 'import pptx' >/dev/null 2>&1 && echo "OK $c" || echo "FAIL $c"
done
```

## 7 实际命令

```bash
# 判定包是否在卷
python3 - <<'PY'
import json
d=json.load(open('/var/lib/docker/volumes/ai-agent-dev-a-next-software-data/_data/software/catalog.json'))
print([e for e in d['entries'] if e['name']=='python.python-pptx'])
PY

# 启用（改 JSON + 重启主服务）
cp -a /data/ai-agent-next/runtime/admin-resources/sandbox/workspace-profiles.json \
  /data/ai-agent-next/runtime/admin-resources/sandbox/workspace-profiles.json.bak-pptx
# 把 "python.python-pptx" 加入目标 profile 的 software 数组
docker restart ai-agent-dev-a-next-server
curl -sS http://127.0.0.1:8059/api/health | head -c 200

# 验收
docker --context ai-agent-sandbox exec <容器名> python3 -c "import pptx; print(pptx.__version__)"
```

## 8 预期结果
- Profile 启用并重启主服务后，新建容器自动挂载 python-pptx，`import pptx` 输出 `1.0.2`。
- 老容器原地补装后，`python3 -c "import pptx; print(pptx.__version__)"` 输出 `1.0.2`，`/workspace/files` 项目文件不受影响。
- 主服务 `/api/health` 返回 `"ok":true`，无运行任务受影响。

## 9 验收标准
- 新容器 `import pptx` 返回 1.0.2。
- 老容器（原地补装后）`import pptx` 返回 1.0.2。
- 主服务 `/api/health` 正常，无运行任务受影响。

## 10 失败处理
| 现象 | 处置 |
|---|---|
| 补装后 `import pptx` 仍失败 | 用容器内 `python3 -c "import site; print(site.getsitepackages())"` 核对 site-packages 路径，重新 `cp` 到正确目录 |
| 改 Profile 后主服务重启异常 | 恢复备份的 `workspace-profiles.json` 并重启（见 11 回滚步骤） |
| 管理员 API 认证失败，`refresh-software` 不可用 | 用页面保存软件选择或原地补装替代（现场遗留不确定性，已用此法绕过） |
| `--user` 私有安装不进页面清单 | 预期行为：私有安装不共享；正式共享需平台基础发布流程 |

## 11 回滚步骤
- 恢复备份的 `workspace-profiles.json`，重启主服务。
- 原地补装：删除容器内拷入的 `pptx/`、`PIL/`、`lxml/`、`xlsxwriter/`、`typing_extensions.py` 及对应 `*.dist-info`（不影响项目文件）。
- 从零发布：恢复应用前的 `catalog.json`，或 `base apply` 上一版平台基础包。

## 12 操作记录
| 时间 | 操作 | 结果 | 验证 |
|---|---|---|---|
| 2026-12-17 | `default`/`baozong-dev` profile 加入 `python.python-pptx`，63 个老容器原地补装 | 成功 | 全部 `import pptx` → 1.0.2；`/api/health` 正常 |
| | | | |
