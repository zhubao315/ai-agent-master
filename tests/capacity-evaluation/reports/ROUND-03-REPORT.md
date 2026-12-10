# Round 03 · Production Acceptance Report

- 版本：**1.3.0**
- 日期：2026-12-10
- 范围：企业级生产验收与算力决策（Production Acceptance）
- 结论：**技能级验收通过**（90/100，达到第三轮门槛 90；阻断性缺陷 0）
- 交付级结论：**条件化可交付**，不等于真实硬件生产就绪

## 1. 回归基线

```text
Round 01: PASS
Round 02: PASS
Round 03: PASS
```

Round 03 开始时，v1.2.2 的 74 项测试全部通过。

## 2. 测试执行

```text
tests/capacity-evaluation/round-03-production/
tests/capacity-evaluation/reports/round-03-outputs/
```

输出：

```text
scenario-a.json
scenario-b.json
scenario-c.json
scenario-d.json
scenario-e-empty-cost.json
scenario-e-complete-cost.json
scenario-f-benchmark.json
data-governance.json
topology.json
```

## 3. 场景 A：50 并发 / 70B BF16

### 输入

```text
模型: llama-3.1-70b
硬件: h200-sxm
并发: 50 同时生成请求
输入: 4096 Token
输出: 1024 Token
权重: BF16
KV: FP8
框架: vLLM
节点: 8 卡整机
API: OpenAI-compatible
要求: HA + monitoring + logs + recovery
```

### 三档结果

| Tier | KV | Safety | Concurrency | Accelerators | Nodes |
|---|---|---:|---:|---:|---:|
| conservative | BF16 | 0.20 | 60 | 3 | 1 |
| baseline | FP8 | 0.15 | 50 | 2 | 1 |
| aggressive | FP8 | 0.10 | 50 | 2 | 1 |

Baseline 数值：

| 项 | 值 |
|---|---:|
| BF16 权重 | 141.0 GB |
| FP8 KV Cache | 41.943 GB |
| 运行时开销 | 14.1 GB |
| 总需求 | 197.043 GB |
| 单卡可用 | 119.85 GB |
| TP | 2 |
| PP | 1 |
| DP | 1 |
| 单机 8 卡可放下 | true |
| GPU 级 N+1 | +1 accelerator |
| 节点级 N+1 | ×2 nodes |
| FP8/INT8 KV alternative | 2 accelerators |

输出：

- single-card / single-machine
- TP/PP/DP，MoE 场景有条件 EP
- KV / 显存 / KV 驻留 / runtime
- network / storage / NVMe
- BOM
- Mermaid topology
- HA / monitoring / logs / tracing / recovery
- SLA risks
- procurement recommendation
- conservative / baseline / aggressive

明确限制：50 并发不能唯一决定硬件；需要 QPS、请求分布、TTFT/TPOT/P95/P99、利用率和实测校准。无实测吞吐时 `final_accelerators=null`。

## 4. 场景 B：多模型共享集群

测试模型：

```text
70B 通用大模型
32B 推理模型
14B 业务模型
7B 轻量模型
Embedding (BGE-M3)
Reranker (BGE-Reranker-v2-M3)
Agent（调用主模型 + Embedding + Reranker + 工具，按调用链拆分）
```

结果：

- `plan_enterprise_multi_model()` 生成保守显存下界汇总。
- 生成 `nodes_known_lower_bound`（known sum）。
- Embedding/Reranker 不走 Decoder KV，需 `memory_gb` 或 `accelerators` 明确提供。
- 未知多模态模型保持 unknown。

治理输出：

- resource isolation
- priority + per-tenant quotas
- model prioritization
- shared cluster vs dedicated cards
- memory fragmentation
- resource contention
- model load/unload
- Prefix Cache shared + isolated
- elastic scaling
- workspace/skill/tool isolation（建议）

未实现完整 scheduler、真实 GPU fragmentation 仿真或生产级 shared Prefix Cache 收益预测。

## 5. 场景 C：国产算力替代方案

对比平台：

1. NVIDIA H200
2. Huawei Ascend 910C
3. Kunlunxin P800
4. Cambricon MLU370
5. Hygon K200
6. MetaX C500
7. Moore Threads S5000

每项输出：

- `recommended_engine`
- `compatibility_status`
- `model_adaptation`
- `software_maturity`
- `deployment_complexity`
- `ops_requirements`
- `extensibility`
- `migration_cost`
- `risks`
- `production_ready_candidate`
- `production_ready`
- `real_machine_verified`
- `requires_real_machine_validation`

### 当前证据结果

| Platform | Confidence | Candidate | Production Ready |
|---|---|---|---|
| H200 | A | true | false（无 real_machine_verified） |
| Ascend 910C | B | true | false |
| Kunlunxin P800 | D | false | false |
| Cambricon MLU370 | D | false | false |
| Hygon K200 | D | false | false |
| MetaX C500 | D | false | false |
| Moore Threads S5000 | B | true | false |

`production_ready_candidate` 只表示数据库级兼容/交付/置信度候选；`production_ready=true` 还要求 `real_machine_verified=true`。本轮没有实机证据，所以全部 `production_ready=false`。

## 6. 场景 D：测试环境与生产环境分离

### 测试环境

用途：

- 开发调试
- 模型验证
- 功能测试
- 性能压测
- 故障演练

输出 baseline / peak / accelerators / nodes / CPU / memory / NVMe / network / monitoring / isolation。

### 生产环境

用途：

- 正式推理
- 高可用
- 扩容
- 故障恢复
- 版本管理
- 灰度发布

输出 baseline / peak / redundancy / storage / model versioning / rollback / network / HA。

### 示例结果（50 生产并发 + 10 测试并发）

```text
test baseline accelerators: 2
test peak accelerators:    2
prod baseline accelerators: 2
prod peak accelerators:    2
separate combined:          4
```

分离部署不重复计入可用容量；共享集群需要 namespace + quota + priority + isolation。

## 7. 场景 E：成本与投资估算

新增 `calculate_cost()`。

支持参数化：

- accelerator_count / accelerator_unit_price_usd
- server_count / server_price_usd
- network_price_usd
- storage_price_usd
- rack_price_usd
- cooling_price_usd
- software_license_usd
- software_maintenance_per_year_usd
- annual_opex_usd
- accelerator_power_watts
- electricity_usd_per_kwh
- pue
- annual_output_tokens_m
- annual_requests
- utilization
- hours_per_year
- cost multiplier range

输出：

- CAPEX
- annual OPEX
- 3-year TCO
- cost per million output tokens
- cost per request
- resource utilization
- idle waste
- cost range
- sensitivity
- key price variables
- `capex_complete`
- `annual_opex_complete`
- `no_price_data`

### No-price test

```text
accelerator_count=6
capex=null
tco_3y=null
status=no_price_data
```

### Synthetic complete test（仅验证公式，非市场报价）

```text
CAPEX=$295,000
annual_opex≈$68,181
TCO_3y≈$499,543
cost_per_million_output_tokens≈$277.52
cost_per_request≈$0.2775
```

这些数字来自测试人工传入价格，**不是采购报价**。

## 8. 场景 F：生产性能验收

`benchmark-plan` 输出 `benchmark-template + schema`。

必测：

- model + model revision
- accelerator + accelerator_count
- driver/runtime + engine + engine_version
- quantization
- TP/PP/EP
- input/output distributions
- concurrency ladder 10/20/50/100/200/500/1000
- fixed concurrency / fixed rate / burst / long duration / mixed / recovery

指标：

- TTFT P50/P95/P99
- TPOT P50/P95/P99
- E2E P50/P95/P99
- ITL
- Request throughput
- Input/Output Token Throughput
- KV Cache Usage
- KV Cache Utilization
- Preemption
- accelerator utilization
- memory utilization
- power
- error rate / failed requests
- test duration

首个强制场景：70B BF16、50 active、4K input、1K output；FP8/INT8 备选但不可与 BF16 混比。

可复现要求：模型版本、硬件、软件版本、量化、输入输出、并发、统计口径全部固定。当前 `benchmark-catalog.records=[]`，不输出虚构实测。

## 9. 数据治理

`check_data_governance()` 输出：

- source_url / evidence_url
- source_date
- last_verified
- confidence A/B/C/D
- status
- stale_records
- conflicts
- version history
- update policy
- counts

`compare_records()` / `generate_update_report()` 输出 added / removed / changed + PR review 建议。

周期：每周检查关键发布与兼容破坏；每月更新；每季度生态复核。来源优先官方；不自动覆盖已审核生产数据。

## 10. 本轮缺陷与修复

| ID | 缺陷 | 修复 | 复测 |
|---|---|---|---|
| P01 | `production_ready` 可能只凭文档兼容 + shipping 判定 | 拆 `production_ready_candidate` + `real_machine_verified`；后者必需 | Scenario C |
| P02 | `check_data_governance` 误要求 compatibility.source_url | 改用 `evidence_url` | data-governance |
| P03 | `benchmark-plan` 未输出 schema | 合并 schema + metric definitions + required fields | Scenario F |
| P04 | Benchmark metric `KV_cache_usage` 缺失 | 增加 `KV_cache_usage` / `KV_cache_utilization` | Scenario F |
| P05 | `node_count_node_level_nplus1` 基线未 +1 | 正确计算 N+1 node count | Scenario A |
| P06 | `node_count_gpu_level_nplus1` 命名与计算核对 | 计算 +1 accelerator 后节点数 | Scenario A |
| P07 | `accelerators_per_node` 已传但残留警告 | 过滤并写入 BOM servers | Scenario A |
| P08 | `memory_fragmentation` 表述不可测 | 增加显式 memory fragmentation / 显存碎片 | Scenario B |
| P09 | `kunlunxin-native` 兼容记录指向缺失引擎 | 新增 `kunlunxin-native` 引擎记录，状态 unknown | Scenario C |
| P10 | 测试自身误判 stale / h200 production ready | 改测试断言，不放宽实现 | Round 03 |

## 11. 回归与最终测试

```text
npm test: PASS
validate-skill: OK
structure: PASS
tests/capacity:                         42
tests/capacity-evaluation/round-01:     11
tests/capacity-evaluation/round-02:      9
tests/capacity-evaluation/round-03:      9
tests/capacity-evaluation/regression:   12
总计:                                    83 tests OK
```

## 12. 评分

### 技能实现评分

| 维度 | 权重 | 得分 | 说明 |
|---|---:|---:|---|
| 计算准确性 | 20 | 18 | 权重/KV/并发校验；特殊架构待实测 |
| 硬件知识库 | 15 | 12 | 57 accelerators；多数 D 级 |
| 引擎选型 | 15 | 12 | 23 engines + 24 compat；无实测 Benchmark |
| 鲁棒性 | 15 | 14 | Round 02 + Round 03 |
| 性能评估 | 10 | 7 | Benchmark 标准完成，无真实测量 |
| 国产算力 | 10 | 7 | 多平台对比完成，多数 unverified |
| 企业架构 | 10 | 9 | HA/测试生产/多模型/拓扑/BOM |
| 数据治理 | 5 | 5 | 来源/过期/冲突/版本/PR 审核 |
| **总计** | **100** | **90** | **技能级第三轮通过** |

### 生产部署就绪度（独立判断）

```text
conditional
```

阻断交付级 `production_ready=true` 的外部条件：

- 真实硬件 + 目标框架版本实机验证
- 真实模型量化文件与算子支持
- TTFT / TPOT / P95/P99 / KV / Preemption 实测
- 真实询价
- N+1 / 故障恢复 / 容灾演练
- 国产平台官方/厂商兼容证据
- SLA / 容量安全系数定标

## 13. 当前未实施

- 真实 Benchmark 数据。
- 自动数据爬虫 + 自动 PR 生成（已有 `compare_records` / `generate_update_report`，未接定时任务）。
- 真实 BOM 采购价。
- 完整 BOM / rack / power / cooling 数值。
- 真实 scheduler / GPU fragmentation 仿真。
- 真实 multi-cloud / multi-node 压测。
- 实机国产化替代验证。
- 生产上线。
