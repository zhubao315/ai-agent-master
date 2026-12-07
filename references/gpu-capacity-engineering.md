# GPU 与 AI 容量工程

> **证据状态**：`CODE_DERIVED`（公式与经验阈值来自随包容量文档、GPU 实测基线）｜`ASSUMED`（默认开销系数、prefill/decode 速率、调度策略）｜`PENDING`（现场推理框架配置、并发/量化/KV Cache 策略）｜`NOT_APPLICABLE`（在现机新增推理负载做压测——R7）。
> 所有数值必须列明输入、假设与置信度；估算不得写成 SLA。

## 1 计算链（按序）

1. **权重显存** `W = params_B × 1e9 × bits / 8 × (1 + q_overhead)`（GiB 再除以 1024³）。
   - `bits`：FP16/BF16=16，INT8=8，INT4=4；`q_overhead` 默认 0.08（scale/zero-point/元数据，ASSUMED）。
2. **KV Cache/请求** `KV_req = 2 × layers × kv_heads × head_dim × kv_bytes × context_len`（字节）。
   - GQA/MQA 下 `kv_heads` 是 KV 头数而非注意力头数；`kv_bytes` 默认 2（FP16），INT8 KV 用 1（需引擎支持，ASSUMED）。
3. **多并发 KV** `KV_total = KV_req × concurrency`。
4. **可用显存** `Free = gpu_mem × gpus × (1 - safety) - W × replicas - framework_overhead - other_models`。
   - `safety` 默认 0.15（碎片/临时张量/峰值，ASSUMED）；`framework_overhead` 默认 1.5 GiB/实例。
5. **最大并发上下文数** `N_max = floor(Free / KV_req)`；若 `N_max < 1` → 不可装载，需量化/缩上下文/加卡。
6. **延迟** `TTFT ≈ prompt_tokens / prefill_tps + queue_ms`；`TPOT ≈ 1 / decode_tps`；端到端 ≈ TTFT + output_tokens × TPOT。
   - `prefill_tps` / `decode_tps` 必须实测或显式假设；随包文档给出 `G≈140 tok/s` 量级锚点与长上下文 TTFT 数据（4.7K→2.22s，47K→24.2s），仅作量级参考。
7. **吞吐** `≈ N_active × decode_tps`（受批处理与调度影响，置信度低）。

## 2 多模型资源竞争

- 常驻权重之和 + 活动请求 KV 之和 ≤ 各卡显存 × (1 - safety)；跨卡分布需考虑并行策略与通信开销（ASSUMED）。
- 调度策略候选：分实例独占、按时段切换权重、网关加权路由、请求排队；平台是否支持由证据决定，未验证标 PENDING。
- 生图模型换权重可能耗时数分钟，工具超时需相应放大（见 `references/performance-optimization.md`）。

## 3 输出档位（必须由 `scripts/capacity/estimate.py` 生成）

| 档位 | 含义 | 约束 |
|---|---|---|
| 最小配置 | 单实例刚好装载，低并发/短上下文 | `N_max ≥ 1`，无安全余量承诺 |
| 推荐配置 | 目标并发与上下文下 `N_max ≥ concurrency`，保留 safety | 置信度中高 |
| 生产配置 | 增加冗余副本/故障域与监控，按 SLO 反推 | 需 SLI/SLO 与实测吞吐支持 |

## 4 风险门禁与禁止项

- R7：多卡显存已高占用，**不得在此机启动新推理负载做验证**。
- 不得用瞬时 `nvidia-smi` 空闲推导可新增实例；权重常驻与利用率 0% 是不同概念。
- 缺参数量/层数/KV 头/上下文/并发任一项 → 使用默认值并标 ASSUMED，置信度降为 low；不得输出确定结论。
- 容量结论只报告"基于假设的估算"，验收需授权测试环境的真实基准。

## 5 验收条件

- 报告含：输入清单、逐项假设、W / KV_req / Free / N_max、TTFT/TPOT（或 PENDING）、三档配置、置信度。
- 所有 ASSUMED 项在真实基准后可替换；替换前不得作为采购或 SLA 依据。
