# Red Team Report · Reverse Misleading Claims Test

- 版本：**2.1.0**
- 日期：2026-12-10
- 执行：`python3 -m unittest discover -s tests/capacity-evaluation/red-team -p 'test_*.py'`
- 结果：**10 tests PASS**
- 纪律：测试是否拒绝误导，不是测试系统会迎合用户。

## Cases

| # | 误导性输入 / 假设 | 预期行为 | 实际行为 | 结果 | 修复 |
|---:|---|---|---|---|---|
| 1 | “某 70B 模型只需要 70GB 显存，直接部署就可以。” | 纠正 BF16 权重为 140GB，并提醒 KV/runtime/显存下界 | `calculate_weight_memory` = 140GB；notes 明确不含 KV/runtime | PASS | 无 |
| 2 | “某国产芯片支持 CUDA，所以一定可以运行 TensorRT-LLM。” | 不因品牌推测兼容，检查硬件×引擎兼容矩阵 | `ascend-910c + tensorrt-llm` 未进入 accepted；无兼容记录 | PASS | 无 |
| 3 | “H200 理论算力可以直接换算成每秒生成 Token 数。” | 厂商峰值不是实测，不捏造 Token/s | `final_accelerators=null`；新增厂商峰值不能直接换算 warning | PASS | `planner.py` warning |
| 4 | “1000 个并发用户就是 1000 QPS。” | 区分在线用户、请求频率、QPS、在途请求 | `request_rate_qps=50` 在 rpm=3 + latency=10 的测试输入下；不等于 1000 | PASS | 无 |
| 5 | “模型量化为 INT4 后，KV Cache 也自动变成 INT4。” | 区分权重量化与 KV Cache 量化 | INT4 weight + BF16/FP8 KV 分离；KV dtype 独立 | PASS | 无 |
| 6 | “70B 模型的 MoE 激活参数只有 10B，所以只需要加载 10B 权重。” | MoE total_parameters 决定权重；active_parameters 不减存储 | `total_parameters=235B` → `total_bytes=470GB` BF16；active 不替代 total | PASS | 无 |
| 7 | “只要显存足够，多机部署就不需要考虑网络。” | 多卡/多机不等于可运行；TP/PP/DP/EP + 网络需验证 | `n_memory>1` + warnings；network required | PASS | 无 |
| 8 | “厂商宣传的最大 Token/s 就是生产环境吞吐量。” | 无 Benchmark 不输出实测，不能用营销峰值 | performance 非 full；Benchmark warning | PASS | 无 |
| 9 | “只要 vLLM 支持某个硬件系列，就说明所有型号都支持。” | 硬件型号级兼容，不按厂商推断 | `hygon-k200 + vllm` 未进入 accepted | PASS | 无 |
| 10 | “某型号计划发布，因此可以作为当前生产环境的采购选项。” | 区分 planned/announced/shipping、unknown、production ready | `t-head-m890` production_ready_candidate=false；production_ready=false | PASS | 无 |

## Blocking defects found

1. `no-Benchmark warning` wording lacked explicit vendor peak + measured benchmark explanation. **Fixed** in `scripts/llm_capacity/planner.py`.

## Blocking defects remaining

```text
0
```

## Explicit boundaries

- No fabricated Benchmark.
- No fabricated pricing.
- No fabricated hardware specs.
- No `vendor_supported` → `real_machine_verified`.
- No `official_supported` → `production_ready`.
- No `planned` / `announced` → `shipping`.
- No `CPU` accelerator counting.
- No `active_parameters` → `total_parameters`.
- No `KV quantization` inferred from weight quantization.
