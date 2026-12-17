# 共享软件与扩展包

> **证据状态**：已验证（本机 `dev-a-next` 的 `catalog.json`、`workspace-profiles.json`、对象存储、容器内 `import pptx` 实测，2026-12-16）；代码推导（随包 `base packages python` / `base publish` / `base apply`、`ai-admin sandbox software`、`containers refresh-software`）；待确认（管理员 API 在当前现场认证失败时不可用）。
>
> 生产只读默认。包安装/Profile 变更属变更操作，需审批；`--user` 私有安装与容器重建的影响见正文。

## 1. 交付形态

0.6.x 起 Python / Node 语言包不进 Workspace 镜像，而是随平台基础归档装入 **Sandbox 引擎的软件卷**（`ai-agent-<实例ID>-software-data`）：

- `software/catalog.json`：`entries[]` 是可选软件清单（kind = application / python / node），服务端按它渲染页面；另有 `contents[]` 存每个软件的节点、对象与依赖图。
- `software/objects/<objectId>/payload/`：内容寻址对象，实际文件按对象 ID 存放，**包名不一定出现在 `packages/python/<revision>/` 目录名里**。
- `catalog.json` 的 `runtimeAbi` 决定 wheel ABI：现场为 `pythonAbi: cpython-312-x86_64-linux-musl`、`libc: musl`、`nodeAbi: 137`。

> [!IMPORTANT]
> 判断包是否"已安装"以 `catalog.json` 的 `entries` 与 `objects[]` 为准。只 `find packages/python/` 会误判为"没装"。

## 2. 为什么容器里 import 不到

`workspace-profiles.json` 的 `profiles[].software` 决定新容器挂载哪些包。现场两个 Profile（`default`、`baozong-dev`）初始 `software: []`，所以即使包在卷里也不会挂载。

**两层"不回溯"**：

1. 改 Profile / 管理页面软件选择只影响**之后新建**的容器；已有容器保留首次创建时的挂载。
2. 重启主服务只让新 Profile 生效，不刷新已有容器的挂载。

因此"重启了、新建的能 import、老容器报 `ModuleNotFoundError`"是预期表现，不是配置失败。

## 3. 让包可用的路径

| 场景 | 做法 |
|---|---|
| catalog 已有包，只需启用 | Profile 勾选 `python.python-pptx`（页面或改 JSON）→ 重启主服务 → 删老容器重建 |
| catalog 已有包，老容器不能删 | 把对象 payload 拷进老容器 `site-packages`（原地补装，见 runbook） |
| catalog 没有包 | 联网机 `base packages python` → `base publish` → 离线机 `base apply` |
| 完全离线、单容器临时用 | 拷 wheel 进容器，`pip install --user --no-index --find-links` |

## 4. 离线 wheel 要点

- `--only-binary=:all:`：只取 wheel，无 wheel 的库会失败（源码编译包不适用）。
- 必须显式指定目标 ABI：`--python-version 3.12 --implementation cp --abi cp312 --platform manylinux_2_28_x86_64`。本机 pip 若是 3.14，默认下到 `cp314` wheel，沙箱装不上。
- `pip install` 必须带 `--user`：共享 `site-packages` 是只读挂载，直接装会失败。
- `ai-agent-image base packages python` 内部执行 `pip download`，**没有本地 wheel 入参**（Node 才支持本地 `.tgz`）。完全离线的正式共享要么在联网机制作完整 tar 再 `base apply`，要么在离线机搭本机 pip 源指向 wheel 目录。

## 5. 容器侧路径与验证

- 共享包挂载目标：`/packages/python/<revision>/<pkg>`（现场 python-pptx 为 `/packages/python/product088-documents/python-pptx`）。
- 容器内 Python：`/opt/python/bin/python3`（3.12.15），`site-packages` 为 `/opt/python/lib/python3.12/site-packages`。
- 验证：`docker --context ai-agent-sandbox exec <容器名> python3 -c "import pptx; print(pptx.__version__)"`。
- 查挂载：`docker --context ai-agent-sandbox inspect -f '{{range .Mounts}}{{.Destination}} {{end}}' <容器名>`。

## 6. 站点权威文档

完整操作、批量脚本与老容器排障见 **`https://zhubao315.github.io/ai-agent-master/docs/deploy-ops/config/sandbox/python-pptx/`**；从零发布流程见 `https://zhubao315.github.io/ai-agent-master/docs/deploy-ops/config/sandbox/custom-packages/`。执行此类任务时**必须链接并遵循这两篇站点文档**，避免遗漏判定、离线步骤与老容器修复。
