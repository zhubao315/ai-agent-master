# 基础设施自动发现（Infrastructure Discovery）

> **证据状态**：`CODE_DERIVED`（采集字段与口径基于 `audit/`、随包文档与只读命令）｜`PENDING`（未取得授权环境的新采集结果）｜`NOT_APPLICABLE`（K8s 产品负载：运行清单未发现）。
> 生产默认只读。发现阶段不得执行重启、部署、迁移或任何写入。

## 1 目标与原则

1. **先探测、后判断**：工具是否存在、端点是否可达，均先探测；不得假设 OTel/Prometheus/Grafana/K8s 已部署。
2. **事实与推测分离**：报告分 `facts`（命令输出/HTTP 状态）与 `inferences`（由事实推导的判断，附依据与置信度）。
3. **状态口径**：采集成功 → `VERIFIED`；工具缺失/未授权 → `PENDING`；确认不存在 → `NOT_APPLICABLE`；仅文档描述 → `DOCUMENTED`。
4. **不泄露**：地址、凭据、Token、个人数据不写入公开文档；脚本输出默认脱敏地址。

## 2 发现域与采集口径

| 域 | 采集项 | 只读命令/方式 | 缺失时 |
|---|---|---|---|
| OS / CPU / 内存 / 磁盘 | 内核、CPU 核数、内存总量/可用、`/` 与 `/data` 水位 | `uname -sr`、`nproc`、`free -h`、`df -h` | PENDING |
| 网络 | 接口名、地址是否存在（脱敏）、默认路由 | `ip -brief addr`、`ip route` | PENDING |
| 容器运行时 | Docker Engine/Compose、containerd、socket 路径 | `docker info`、`docker ps`、`systemctl is-active` | PENDING |
| Kubernetes | context、nodes、命名空间（只读） | `kubectl config current-context`、`kubectl get nodes` | 默认 NOT_APPLICABLE；发现产品负载才升级 |
| GPU / CUDA / 驱动 | 卡数、型号、显存、占用、利用率、驱动/CUDA | `nvidia-smi --query-gpu=...`、`nvcc --version` | PENDING |
| 模型服务 / API Gateway | 统一网关 `/v1/models`、健康检查、路由名 | 仅 `DISCOVERY_PROBE_ENDPOINTS_ENABLED=1` 时探测本地端点 | PENDING |
| Agent Runtime / MCP | 进程/容器名关键字、Skillshub API、MCP 配置路径证据 | `docker ps` 名称过滤 + 已有 `audit/skill-runtime-audit.md` | PENDING |
| DB / 缓存 / MQ | 进程/容器名、端口监听、卷名 | `docker ps`、`ss -ltn` 名称过滤 | PENDING |
| 外部依赖 / 连通性 | DNS 解析、HTTP 状态（显式目标） | `DISCOVERY_EXTERNAL_HOSTS` + 超时探测 | 默认不探测 |

> 端口开放只说明"有监听"，不等于服务健康；组件版本必须来自镜像标签、API 或配置，不得凭端口推断。

## 3 标准流程

1. 运行 `python3 scripts/discovery/discover.py --out <报告路径>`（默认只读，不探测网络端点）。
2. 如需端点探测，先取得审批，再设置 `DISCOVERY_PROBE_ENDPOINTS_ENABLED=1` 与 `DISCOVERY_PROBE_ENDPOINTS=<host:port,...>`。
3. 对照 `manifest.yaml#compatibility` 校验版本；不一致 → 停止高风险操作。
4. 发现新服务/依赖 → 先更新 `audit/services.md`、`references/services-and-dependencies.md` 与 FDE，再行动。
5. 输出使用 `examples/discovery-report.md` 结构，并符合 `schemas/artifacts.schema.json#/$defs/discoveryReport`。

## 4 风险门禁

- LOW：本地采集；端点探测需审批；禁止对外部系统做未授权扫描。
- 输出不携带凭据；`--out` 写入路径由使用者指定，默认 stdout。
- 不得把"未发现"写成"不存在"：以 PENDING / NOT_APPLICABLE 表述并注明证据边界。

## 5 验收条件

- 报告含 facts / inferences / gaps 三段；
- 每项 facts 有 source 与 status；
- 每条 inference 有基于的事实与置信度；
- 未采集项标 PENDING 而非 PASS；无内部地址泄漏。
