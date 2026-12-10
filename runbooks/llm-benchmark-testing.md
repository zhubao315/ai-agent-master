# 本地大模型 Benchmark 与性能验收

> 证据：references/llm-capacity/benchmarks/benchmark-template.yaml、benchmark-catalog.yaml。Benchmark 需在独立测试环境执行；生产环境默认只读，R7。

## 1 适用版本
- 技能 ≥2.1.0。

## 2 操作环境
- 独立测试环境，无其他推理负载干扰。
- 不在本 runbook 直接提供未核实的框架参数；先核对 `vllm bench serve --help` 或 AIPerf 官方文档。

## 3 风险等级
- **中**：压测会消耗计算、显存和电力，可能影响性能；不得直接压生产。

## 4 前置条件
- 模型 ID + model revision + quantization。
- accelerator_id + accelerator_count + driver/runtime + engine_version。
- tensor_parallel / pipeline_parallel / expert_parallel。
- 输入/输出分布、并发、请求到达模式、测试时长、错误率门槛。

## 5 需要检查的信息

### 首个强制场景

```text
70B BF16
50 个同时活跃请求
input_tokens=4096
output_tokens=1024
```
可选 FP8/INT8，但不能与 BF16 基线混比。

### 并发阶梯

```text
10, 20, 50, 100, 200, 500, 1000
```

### 请求模式

- fixed concurrency
- fixed request rate
- burst traffic
- long duration
- mixed request lengths
- failure recovery

### 负载类型

```text
short:   input 512,  output 128
normal:  input 2048, output 512
long:    input 8192, output 2048
agent:   input 32K,  output 4K + tool calls + shared system prompt
```

### 必测指标

- Request throughput
- Output token throughput
- Input token throughput
- TTFT P50/P95/P99
- TPOT P50/P95/P99
- E2E P50/P95/P99
- ITL（不要与 TPOT 机械互换，需注明工具口径）
- KV cache usage
- KV cache utilization
- Preemption
- GPU/accelerator utilization
- Memory utilization
- Power consumption
- Error rate / failed request count
- Test duration

**比较规则**：只在模型版本、硬件、驱动/Runtime、引擎、量化、输入输出、并发、统计口径一致时比较。

## 6 具体操作
1. `benchmark-plan` 生成模板。
2. 固定版本、种子策略、采样参数、warmup 与 cooldown。
3. 单请求基线 → 阶梯并发 → 混合负载 → 长稳 → 突发 → 故障恢复。
4. 采集监控与日志，但不采集敏感用户数据。
5. 每个结果写入 `benchmark-catalog.yaml` 或 Benchmark PR，标 source_url、tested_at、confidence、status。
6. 未实测平台保持 `records=[]` 或 `unverified`，不输出臆测 Token/s。

## 7 实际命令

```bash
python3 scripts/llm_capacity_planner.py benchmark-plan --format yaml
```

在目标独立测试环境先核对引擎参数：

```bash
vllm bench serve --help
```

具体压测参数必须以目标版本 `vllm bench serve --help` 或 AIPerf 官方文档为准，不在本 runbook 伪造。

## 8 预期结果
- 可复现的压测报告和配置。
- SLA 是否达标的证据。
- 瓶颈判断：Prefill / Decode / KV / Preemption / CPU / Network / Power。

## 9 验收标准
- [ ] 结果可复现。
- [ ] 指标口径明确。
- [ ] 与理论估算分开。
- [ ] 不与厂商营销数字混比。
- [ ] 失败请求、排队、P95/P99 已记录。

## 10 失败处理
| 现象 | 处置 |
|---|---|
| P95/P99 超 SLA | 降并发、扩容、分池、优化 KV/Prefix、调 max_num_batched_tokens，按实测定位 |
| KV cache usage 高 + preemption | 降上下文、降并发、扩显存或 KV 量化 |
| TTFT 高 | 检查 Prefill、Chunked Prefill、请求长度、排队 |
| TPOT 高 | 检查 Decode、KV 带宽、并发、量化、MTP/Speculative |

## 11 回滚步骤
- 停止压测，清理测试请求，保留原始日志。
- 配置变更回滚到测试前版本。

## 12 操作记录
| 时间 | 模型 | 硬件 | 并发 | TTFT | TPOT | P95 | 错误率 | 结论 |
|---|---|---|---|---|---|---|---|---|
| | | | | | | | | |
