# SRE 与可靠性治理（v2）

> **证据状态**：`CODE_DERIVED`（SLO 门槛与探针合同来自随包容量/部署文档）｜`ASSUMED`（错误预算策略、MTTR 口径、SEV 分级为本技能建议）｜`PENDING`（现场 SLI 数据、正式 SLA、演练记录）｜`NOT_APPLICABLE`（声称已通过演练或已满足 SLA）。
> 生产默认只读；演练与恢复属 HIGH 变更，须审批 + 备份 + 窗口 + 回退点。

## 1 SLI / SLO

| SLI | 口径 | 门槛（CODE_DERIVED） | 数据源 | 状态 |
|---|---|---|---|---|
| 健康可用率 | 三探针成功数 / 总探测数 | 200/true | `/api/health`、`/health`、`/healthcheck` | CODE_DERIVED |
| 浏览延迟 | 每域 100 并发 P95 | ≤500 ms | 压测/网关日志 | CODE_DERIVED |
| 管理接口延迟 | 200 并发只读 P95 | ≤800 ms | 同上 | CODE_DERIVED |
| 对话首包 | 流式 TTFT P95 | ≤3 s（模型目标 <2 s） | `durationMs` / 模型日志 | CODE_DERIVED |
| 模型路由成功率 | 目标路数 30 min 成功率 | >99% | GPUStack usage | CODE_DERIVED |
| 任务成功率 | 成功任务 / 总任务 | 无现网数据 | `evals/cases.json` | NOT_TESTED |

- SLO 必须写明窗口（如 30d）、计算口径与排除项；未取得现场数据前所有"达标"结论为 NOT_TESTED。
- 先由 `scripts/observability/probe.py` 确认信号是否存在，再定义 SLI；没有数据源的 SLI 标 PENDING。

## 2 错误预算

- `预算 = 1 − SLO`；`已消耗率 = 坏事件数 / 预算总量`；`燃烧率 = 当前窗口坏率 / (1−SLO)`。
- 建议策略（ASSUMED，须平台 owner 确认）：燃烧率 >2 持续 1h 冻结高风险变更；>14 立即回滚最近变更。
- 预算耗尽时只做可靠性整改与只读观察；不得用"再加机器"替代根因分析。
- 无 SLI 数据时预算数值为 PENDING，不得填造。

## 3 MTTR 与故障分级

- MTTR = 平均（发现时间 + 诊断时间 + 修复时间 + 验证时间），按事件记录计算；无记录为 PENDING。
- 分级（ASSUMED）：SEV1 生产不可用/数据风险；SEV2 核心功能降级；SEV3 局部影响有绕行；SEV4 轻微/咨询。
- 分级决定上报路径与复盘要求：SEV1/SEV2 必须复盘，SEV3 可选，SEV4 记录即可。

## 4 Incident Management

1. 发现（探针/告警/用户报告）→ 2. 分级 → 3. 只读取证固化 → 4. 缓解（审批 + dry-run + 回退点）→ 5. 恢复验证（真实调用）→ 6. 复盘与改进。
- 取证：状态快照、探针、资源水位、错误分布、四级 ID；不输出凭据。
- 事件期间禁止升级、禁止停用事件加固单元、禁止未审批的重启/切换。

## 5 故障复盘

- 使用 `runbooks/postmortem.md`：时间线、影响面、根因（含贡献因素）、检测gap、MTTR、改进项（owner + 截止日 + 验证方式）。
- 无指责原则；复盘结论必须回到证据账本与 SLI 口径；未关闭改进项进入迭代路线图。

## 6 容灾演练与备份恢复验证

| 演练 | 依据 | 门禁 | 当前状态 |
|---|---|---|---|
| 三探针 + 业务冒烟 | `runbooks/health-check.md` | LOW | 可执行（需授权环境） |
| Sandbox 双引擎重启两轮（MainPID/ifindex 不变） | `runbooks/restart.md` | MEDIUM | NOT_TESTED |
| 备份恢复（无业务写入实例，`restore` 替换不合并） | `references/backup-restore.md` | HIGH | NOT_TESTED |
| 升级回滚（两服务各自回退） | `runbooks/upgrade.md`、`rollback.md` | HIGH | NOT_TESTED |
| 故障注入（限流/上游失败） | `runbooks/fault-scenarios.md` | HIGH，仅测试实例 | NOT_TESTED |

- 备份恢复验证：先核对备份 `manifest.json` 逐文件 sha256 → 在无写入实例恢复 → 核对项目/配置/模型/Workspace/字体 → 记录 RTO。
- 演练记录必须含审批单、时间、基线、观测值、偏差、恢复耗时、结论；缺失即未演练。

## 7 可靠性改进闭环

- 改进项来源：复盘、错误预算燃烧、评测回归、场景测试缺口。
- 每项写：问题 → 证据 → 措施 → owner → 截止 → 验收指标 → 状态；不接受"加强监控"之类无验收标准的条目。

## 8 禁止项

- 无数据不得声称满足 SLA；无记录不得声称具备恢复能力。
- 不得把静态结构 PASS 写成可靠性验证 PASS；不得虚构演练时间或 RTO。
