# 示例：基础设施架构发现报告（脱敏）

> 用途：展示 v2.0 发现报告结构与事实/推测分离写法。
> 数据来源：`audit/platform-audit.md`、`audit/architecture.md`、`audit/resource-baseline.md`、`audit/services.md`（2026-11-24 实测）。
> 本示例**不是**新的运行时采集；所有条目按六态标注。地址已用 `<内部端点>` 占位。机器可读契约见 `schemas/artifacts.schema.json`。

```
schema_version: 2.0
mode: read-only
target: <产品实例逻辑名>
collected_at: 2026-11-24（原始证据）/ 2026-12-07（整理）
```

## Facts（采集事实）

| 域 | 项 | 值 | 来源 | 状态 |
|---|---|---|---|---|
| os | kernel | Linux 7.0.0-43-generic | `uname -sr` 实测 | VERIFIED |
| cpu | logical_cores | 128 | `nproc` | VERIFIED |
| memory | summary | 499 GiB 总 / 408 GiB 已用 / 91 GiB 可用 | `free -h` | VERIFIED |
| disk | `/data` | 1.8T，已用 1.3T（80%），可用 343G | `df -h` | VERIFIED |
| container | engine | Docker + Compose v5.5.1，独立 Sandbox 引擎 | `docker ps` / `systemctl` | VERIFIED |
| container | services | 5 个产品容器 healthy/running | `audit/services.md` | VERIFIED |
| kubernetes | workload | 仅 default context，无产品负载 | `kubectl` 观察 | NOT_APPLICABLE |
| gpu | devices | 7× RTX 4090，每卡 49140 MiB；多卡 >47 GiB 常驻 | `nvidia-smi` | VERIFIED |
| gpu | driver / cuda | 精确版本未采集 | — | PENDING |
| agent runtime | Skillshub | 私有 SKILL.md 上传/读回/删除往返成功 | `audit/skill-runtime-audit.md` | VERIFIED |
| agent runtime | 真实会话调用 | `/api/invoke` HTTP 400（模型上游不可达） | `install-verification.md` | BLOCKED/PENDING |
| model service | default model | `glm-5.3-flash-local` → `<内部模型端点>` | `/api/health` + 文档 | VERIFIED（需复核） |
| mcp | admin 配置接口 | HTTP 403 `CUSTOM_TOOL_MANAGEMENT_DISABLED` | 事件加固实测 | VERIFIED |
| data store | 主库 | SQLite 单文件；ONLYOFFICE 自带 PG/Redis/RabbitMQ 卷 | 路径实测 | VERIFIED |
| data store | 向量库/RAG | 未发现 | 运行清单 | NOT_APPLICABLE |
| endpoint probe | 外部依赖 | 未探测（需审批） | — | NOT_APPLICABLE |

## Inferences（推测，必须附依据）

| 判断 | 基于 | 置信度 |
|---|---|---|
| 容量瓶颈更可能在文档转换/命令总线/SQLite 写锁，而非 GPU 算力 | `references/resource-assessment.md` 随包实测表 | medium |
| 多卡显存高占用是权重常驻，不等于可释放显存 | `nvidia-smi` 利用率 0% + 显存 >47 GiB | medium |
| 平台原生支持标准 Agent Skills 格式，但"可安装"不等于"可调用" | Skillshub 往返 VERIFIED + 调用 BLOCKED | high |

## Gaps（证据缺口）

- 推理框架类型（vLLM/SGLang/其他）与启动参数 → PENDING（无源码/容器参数）。
- OTel / Prometheus / Grafana 是否部署 → PENDING（先运行 `scripts/observability/probe.py`）。
- 模型上游存活状态与现场并发/量化/KV Cache 策略 → PENDING。
- K8s 产品负载、外部依赖连通性 → 未探测（需审批）。

## 纪律

- 不得把 PENDING / NOT_APPLICABLE 写成 PASS。
- 端口监听只证明存在，不证明健康或版本。
- 新采集结果出现时，先更新 `audit/` 与 FDE，再更新 references/runbooks。
