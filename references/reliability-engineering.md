# 可靠性工程（SLI / SLO / 错误预算 / 故障演练）

> **证据状态**：`CODE_DERIVED`（SLO 门槛与探针合同来自随包容量/部署文档）｜`ASSUMED`（错误预算与演练频率为本技能建议，非平台承诺）｜`PENDING`（现场真实 SLI 数据、平台 SLA、告警通道）｜`NOT_APPLICABLE`（声称平台已通过演练或已满足 SLA）。
> 生产只读；演练属于 HIGH 变更，须审批 + 维护窗口 + 备份 + 回退点。

## 1 适用场景

- 为升级、模型切换、参数调优设定可验收的量化门槛。
- 评估是否触发扩容/降级（阈值见 `references/resource-assessment.md` §5）。
- 规划恢复演练与故障注入（仅在授权测试实例）。

## 2 SLI 候选与口径（须现场采集后定型）

| SLI | 口径 | 门槛（CODE_DERIVED，随包文档目标） | 状态 |
|---|---|---|---|
| 健康可用率 | 三探针成功数 / 总探测数 | 探针 200/true | CODE_DERIVED |
| 浏览延迟 | 每域 100 并发 P95 | ≤500ms | CODE_DERIVED |
| 管理接口延迟 | 200 并发只读 P95 | ≤800ms | CODE_DERIVED |
| 对话首包 | 流式 TTFT P95 | ≤3s（模型目标 P95 <2s） | CODE_DERIVED |
| 文档体验 | 首屏 <5s；转换内存 <85% 配额 | — | CODE_DERIVED |
| 模型路由成功率 | 目标路数 30 分钟成功率 | >99% | CODE_DERIVED |
| 任务成功率 | 成功任务 / 总任务 | 无现网数据 | PENDING（见 `agent-evaluation.md`） |

> 错误预算 = 1 − SLO，按滚动窗口计算。预算耗尽时冻结高风险变更、先做可靠性整改（ASSUMED，须平台 owner 确认）。

## 3 标准 Runbook 与演练

| 演练 | 依据 | 门禁 |
|---|---|---|
| 三探针 + 业务冒烟 | `runbooks/health-check.md` | LOW，只读 |
| Sandbox 双引擎独立重启两轮（验证 MainPID 与 `docker0` ifindex 不变） | `runbooks/restart.md` | MEDIUM，审批 + 备份；仅测试实例 |
| 备份恢复演练（无业务写入实例，`restore` 替换不合并） | `references/backup-restore.md` | HIGH，审批 + 窗口 |
| 升级回滚演练（两服务各自单独回退） | `runbooks/upgrade.md`、`runbooks/rollback.md` | HIGH，审批 + 全量备份 |
| 故障注入（限流/过载/上游失败） | `references/performance-optimization.md` §4 | HIGH，仅测试实例，禁止在本机新增推理负载（R7） |

演练必须记录：时间、目标实例、审批单、前置基线、观测值、偏差、恢复耗时、结论与遗留项。未记录即视为未演练。

## 4 风险门禁

- 无 SLI 数据不得声称"满足 SLA"；无演练记录不得声称"具备恢复能力"。
- 事件加固单元 `ai-agent-incident-containment-20261115.service` 不得停用（见 `references/security-guide.md`）。
- `/data` 80% 水位与 GPU 高占用是已知约束（R5/R7），演练前复查。

## 5 自动化测试与验收

| 测试 | 状态 |
|---|---|
| SLI 口径与证据来源引用完整性 | 静态检查 |
| 探针命令可执行性 | NOT_TESTED（需授权） |
| 错误预算计算脚本 | NOT_APPLICABLE（未取得 SLO 契约，不虚构） |
| 演练记录完整性 | 静态检查模板存在；实际演练 NOT_TESTED |

**验收条件**：每个 SLI 有口径、数据源、门槛与证据状态；高风险演练有审批/备份/回退点；结论只写"已验证的门限"与"未验证项"，不写推测值。
