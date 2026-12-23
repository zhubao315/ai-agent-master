# 第二套 0.10.3 环境部署与 10 轮实测（dev-b-next，2026-12-23）

驱动方式：**8060 平台内 ops-master Agent**（`/api/invoke`，`turn.modelId=qwen4-35b-a3b`）产出方案/判据与迭代回写，operator 在宿主机执行并回贴输出；共 10 轮 R1–R10。

## 1. 环境身份

| 项 | 值 |
|---|---|
| deploymentId / 数据根 | `dev-b-next` / `/data/ai-agent-dev-b-next` |
| 端口 | HTTP 8064 / Agent 8065 / ONLYOFFICE 8066 / Quse 8067 / Preview 8068 / 服务预览 38088–38095 |
| 主引擎 | `default`（与 8060 实例共用主引擎、端口完全隔离） |
| 独立 Sandbox 引擎 | `ai-agent-sandbox-b`（`containerd-sandbox-b.service` + `docker-sandbox-b.service`，socket `/run/docker-sandbox-b/api/docker.sock`，数据 `/data/docker-sandbox-b`，默认桥 `ai-sb-default-b` 172.30.241.1/24，Workspace 网 `ai-agent-dev-b-next-sandbox-net` / `ai-sandbox-b0` 172.30.242.0/24，uplink ens4f0 定向 iptables） |
| 三引擎 ID | main `3d423ddc…` / sandbox-a `e13df3f0…` / sandbox-b `12c8ea4f…` |
| 平台基础 | `20261222.standard.1`（26 项，`runtimeAbi=cpython-312-x86_64-linux-musl`） |
| 版本 | Product 0.10.3，主镜像 `ai-agent:20261222.1797915072-amd64`，ONLYOFFICE r19-fonts3 |

## 2. 安装（官方流程）

`check.py`（内核 7.0.0-48-generic ≥5.6）→ 第二套 sandbox 引擎 → `ai-agent-image base verify/apply/inspect` → `config-init --mode internal` → `config-sandbox` → `install --release release.json`（me 密码仅 stdin）。安装后 `verify --scope all` **20/20 全过**。

## 3. 十轮实测摘要

| 轮 | 内容 | 关键结果 |
|---|---|---|
| R1 | License + 模型只读方案 | machineCode 稳定且与 8060 相同（宿主级绑定）；`/v1/models` id 精确匹配 |
| R2 | 激活 + 模型注册 | 文件式投放 registration-code（600）+ 重启 → license active（2027-12-31）；`POST /api/admin/models`（camelCase，必填 id/apiStyle）201 + `PUT /api/admin/models/default` 200 → `/api/health` model=`qwen4-35b-a3b-ud-q4_k_xl` |
| R3 | 8065 功能矩阵 T0–T6 | T0/T1/T3/T5 PASS；新实例需先建 workspace + invoke 带 workspaceRuntime；catalog=26；r19 插件 200 |
| R4 | 技能/Agent 迁移 + 回写 | 私有库上传 2 技能（canonical `bd1110cc…` / `d4b7093a…`）、`skills/install{sourceType:'private',sourceSkill}`、agenthub zip 导出→导入（新 agentId `6d75a13e…`）；8065 invoke 3/3 命中内核门槛与 r19 门禁 |
| R5 | 文件通道 + 引擎隔离 | openat2 三步（PUT 200 44B / GET 逐字节一致 / DELETE 200 removed:true + tree 空）；A 引擎 5xx=0；Agent 跨实例导出仅 agent.json 与 environment.delta.tar 差异 |
| R6 | 安全合规 | 匿名管理路由全 401；host-files/inspectImage/crt/root.crt 全 404；TLS 本地 CA SAN 含 192.168.1.3；registration-code 600、日志凭据 0 命中；回退镜像在位 |
| R7 | 预览 + 容量基线 + 备份 | fs 预览 200/4460B/0.01s、负向 400；sql 预览必填 sql、未启 mini-gdmp→503 环境性 PENDING；L1/L2/L4 全 100% completed（p50 0.35/0.29/0.98s，5xx=0）；`backup --full-backup` 补建 |
| R8 | 回退就绪 + W 汇总 | backup.json 含四服务镜像锚点；rollback `--help` 与前置 P1–P5/触发 T1–T3 成文；W1–W23 双栏回写清单 |
| R9 | 迭代优化落盘 | ops-master OPS-GUIDE 持续回写 W1–W23；ai-agent-master SKILL.md §5 内联紧凑速查（≤90 行、无地址字面量），同版本 0.10.3-r2 替换发布 |
| R10 | 全量回归 | 8060/8065 双实例 verify 20/20、技能四方一致、ops-master 包同步、台账定版 |

## 4. 证据分级与遗留

- VERIFIED：上述全部实测项；BASELINE-INITIAL：容量基线（静置 ≥10min 复测达标才升 STABLE，不作 SLO 承诺）。
- 环境性 PENDING：`/api/canvas-data/sql/preview` 功能级（smoke 工作空间未启动 mini-gdmp）；OPS-GUIDE 为沙箱单文件技能边界内回写。
- 回退：单镜像锚点 + `backups/full-2026-12-23T04-13-19.484Z-eeea0810`（backup.json 四服务锚点）+ `pre-license-*`；锚点以 image ID 为准，备份≠恢复。
