# 容量计算公式与来源

> 证据状态：代码推导（公式实现见 `scripts/llm_capacity/`）｜已验证（公式由 NVIDIA/HF/vLLM 官方文档或论文背书，见 `sources/update_sources.yaml`）｜待确认（具体模型的 config.json 取值、vLLM 版本默认值）｜不适用（厂商峰值算力直接换算 Token/s）。

## 1. 模型权重

```text
weight_bytes = ceil(total_parameters * bits_per_parameter / 8)
total_bytes  = weight_bytes + quantization_metadata_overhead
```

- `FP32=32, BF16=16, FP16=16, FP8=8, INT8=8, INT4=4`。
- **MoE 用 `total_parameters`，不是 `active_parameters`**；后者只影响每 Token 计算量。
- AWQ/GPTQ/GGUF 等必须用 `weight_bytes_by_precision.<PRECISION>` 的实际字节数覆盖。
- 单位同时输出十进制 GB（10^9）与二进制 GiB（2^30）。

## 2. KV Cache（标准 / GQA / MQA）

```text
KV_bytes_per_token = 2 * L * H_kv * D_h * dtype_bytes
KV_total           = KV_bytes_per_token * unique_tokens
unique_tokens      = prefix_tokens + requests * (tokens_per_request - prefix_tokens)
tokens_per_request = min(input_tokens + output_tokens, window_size or +inf)
```

- `L=num_hidden_layers`；`H_kv=num_key_value_heads`（MQA 为 1）；`D_h=head_dim`，缺失时 `hidden_size / num_attention_heads`。
- 来源：NVIDIA 推理优化博客（A）、HF LLM optimization（A）。两者原文用 `num_heads`，**GQA/MQA 必须换成 KV heads**。
- Prefix Cache 只减少唯一 Token 数；vLLM 只缓存完整 block（A），实际复用率需实测。
- vLLM 实际 KV 字节以启动日志/`--kv-cache-memory` 为准，理论公式只是下限（C）。

## 3. MLA / 混合注意力

```text
MLA_bytes_per_token ≈ L * (kv_lora_rank + qk_rope_head_dim) * dtype_bytes
```

- 来源：DeepSeek-V2/V3 论文（A）。MLA 缓存低秩潜向量与解耦 RoPE key，**禁止套用标准公式**；`num_key_value_heads` 在 MLA config 中失效。
- 本仓库计算器要求提供 `kv_cache_bytes_per_token`，可按 dtype 写成映射（如 `BF16: 20480, FP8: 10240`）；缺失直接拒绝。

## 4. 并发与 Token 速率

```text
lambda  = online_users * requests_per_minute_per_user / 60
Q_model = lambda * model_share * calls_per_request * (1 + retry_rate)
C       = Q_model * W                       # Little's Law
R_in    = Q_model * avg_input_tokens
R_out   = Q_model * avg_output_tokens
```

- 在线用户数、请求到达率、在途请求数、同时 Decode 请求数是四个不同量；必须显式确认输入口径。
- 来源：本仓库 `references/resource-assessment.md`（代码推导）与 Little's Law。

## 5. 加速器数量与显存

```text
M_total   = M_weights + M_KV + M_runtime + M_communication + M_workspace
M_usable  = 单卡物理显存 * (1 - safety_fraction)
N_memory  = ceil(M_total / M_usable)         # 仅显存下界
N_required = max(N_memory, N_throughput, N_prefill, N_latency)
```

- 多卡显存不能简单相加后认为任意模型可运行；TP/PP/DP 拓扑与算子支持必须单独验证。
- 没有实测 `decode_tps_per_accelerator` / `prefill_tps_per_accelerator` 时，`N_throughput/N_latency` 留空，不承诺 SLA。

## 6. 理论最大并发（vLLM 口径推导）

```text
per_req_kv_bytes    = KV_bytes_per_token * (prompt_tokens + max_new_tokens)
max_concurrent_theory = floor(actual_kv_cache_bytes / per_req_kv_bytes)
actual_concurrent <= min(max_concurrent_theory, max_num_seqs, max_num_batched_tokens 可容纳量)
```

- vLLM 文档没有单一封闭公式；该式是 C 级推导，实际值受 `max_num_seqs`、`max_num_batched_tokens`、preemption（V1 默认 RECOMPUTE）限制。
- `--kv-cache-memory` 启动日志给出实际字节数，优先于理论估算。

## 7. 性能校准分级

| 等级 | 条件 | 置信度 |
|---|---|---|
| 理论估算 | 只有硬件规格、模型结构与公式 | C |
| 基准推算 | 同硬件/模型/精度/框架的可复现 Benchmark | B |
| 实机验证 | 实际部署、压测与监控验证 SLA | A |

禁止把厂商标称 FP8/FP16 峰值算力直接换算为 Token/s。压测指标口径见 `benchmarks/benchmark-template.yaml`。

## 8. 来源索引

见 `sources/update_sources.yaml`。关键来源 ID：

- `nvidia_inference_optimization`：标准 KV 公式与连续批处理（A）。
- `hf_llm_optimization`：MQA/GQA KV 公式（A）。
- `deepseek_v2_paper` / `deepseek_v3_paper`：MLA 与 MoE（A）。
- `vllm_optimization` / `vllm_kv_cache_memory_flag` / `vllm_prefix_caching`：vLLM 实际显存与调度口径（A，版本敏感）。
- `nvidia_h200` / `nvidia_h100` / `nvidia_dgx_b200` / `huawei_ascend_950pr` / `huawei_ascend_950dt`：硬件规格（A/B/D 按记录）。
