# Round 02 · Robustness Test Report

- 版本：**1.2.2**
- 日期：2026-12-10
- 范围：复杂场景、国产算力、兼容性、异常输入、混合负载（Robustness Test）
- 结论：**通过**（85/100，达到第二轮门槛 85；阻断性缺陷 0）
- 纪律：未启动推理服务；未在 GPU/NPU 上压测；未编造规格、兼容性、性能或价格

## 1. 测试前状态

Round 01 v1.2.1 已完成：

- 65/65 测试通过。
- 70B BF16、GQA KV、MoE、量化、并发阶梯、引擎分类场景通过。
- 兼容性硬门槛已存在；国产算力 57 条、引擎 22 条、兼容记录 22 条；本轮新增 Ollama 后当前 24 条。

本轮在 v1.2.1 基础上新增，不重写已有能力。

## 2. 测试执行

```text
tests/capacity-evaluation/round-02-robustness/
tests/capacity-evaluation/fixtures/round-02-cases.yaml
```

每个测试均实际执行，关键技能级场景通过 `scripts/llm_capacity_planner.py` 调用。

输出目录：

```text
tests/capacity-evaluation/reports/round-02-outputs/
  abnormal-inputs.json
  cli-smoke.json
  domestic-combinations.json
  load-patterns.json
```

## 3. 国产算力覆盖

### 必测厂商覆盖

已验证数据库候选覆盖：

- 华为昇腾
- 寒武纪
- 昆仑芯
- 平头哥
- 海光
- 沐曦
- 摩尔线程
- 壁仞
- 燧原
- 天数智芯
- 算能
- 景嘉微
- 东方算芯
- 瑞芯微
- 龙芯、飞腾、鲲鹏 CPU
- 曲速科技

### 分层建模

确认 `device_type` 覆盖：

```text
accelerator / board / server / supernode / cpu_host / edge_npu / system
```

确认 CPU 底座不会被 `select_accelerators` 当成 GPU/NPU 加速卡；图形 GPU 默认不进入 LLM 推理候选。单芯片、板卡、服务器、超节点不得混计。

### 组合结果

| 硬件 | 场景 | 结果 |
|---|---|---|
| Ascend 910C | MindIE / vLLM-Ascend / Agent / 生产 | MindIE 或 SGLang Ascend 按场景推荐；版本配套警告已记录 |
| Ascend 950PR | Agent + FP8 | SGLang Ascend 候选，状态 vendor_supported，需 950 kernel / CANN 版本配套 |
| Ascend 950DT | 生产 + BF16 | MindIE 候选，但规格与量产状态为 D 级 / 待核实 |
| Cambricon MLU370 | MagicMind + INT8 | MagicMind 候选（vendor_supported，D 级证据） |
| Hygon K200 | Hygon Runtime + BF16 | 硬门槛淘汰：兼容状态 unknown |
| Moore Threads S5000 | MUSA + BF16 | MUSA 候选（community_supported，待实测） |
| Sophgo BM1690 | Sophon SDK + INT8 | Sophon SDK 候选 |
| T-Head M890 | 通用 | 淘汰：无兼容记录；M890 仍为待核实/未量产口径 |
| Biren BR166 | 通用 | 淘汰：无兼容记录 |
| Enflame L600 | 通用 | 淘汰：无兼容记录 |
| Iluvatar TianGai | 通用 | 淘汰：无兼容记录 |

关键结论：**“国产卡支持”不能只按品牌判断**，必须满足具体硬件 × Runtime × Engine × 模型 × 量化 × 版本组合。

## 4. 兼容性压力测试

已验证状态：

```text
official_supported / vendor_supported / community_supported / experimental / planned / unsupported / unknown
```

硬门槛：

```text
experimental / planned / unsupported / unknown → rejected
```

已测试：

- 硬件支持但引擎不支持。
- 引擎支持但模型结构不确定。
- 模型支持但量化不支持。
- 单卡支持但多卡/多机状态未知。
- TGI archived 不进入新项目。
- Ascend + TensorRT-LLM 没有兼容记录，不会被放行。
- SGLang Ascend 要求 CANN/HDK/TorchNPU/Triton/sgl-kernel-npu 严格版本配套。
- Ascend 950PR/DT 需要 950 专用 kernel 包。
- DeepSeek-V4.1 on Ascend 需要特定 sgl-kernel-npu 算子，不能按 Dense 模型假设。

## 5. 复杂模型场景

### 已有真实/候选结构

- Dense：Llama、Qwen、DeepSeek-V3、Qwen4-35B-A3B。
- MoE：DeepSeek-V3、Qwen4-35B-A3B、DeepSeek-V4.1-Flash-1017。
- GQA：Llama-3.1、Qwen2.5。
- MLA：DeepSeek-V3（缺 `kv_cache_bytes_per_token` 时拒绝精确 KV）。
- hybrid：Qwen4-35B-A3B。
- CED sparse：DeepSeek-V4.1-Flash-1017。
- 多模态：Qwen2.5-VL-7B 候选，额外 Vision Encoder 资源未建模。
- Embedding：BGE-M3。
- Reranker：BGE-Reranker-v2-M3。
- 语音：Whisper-Large-v3。

### 验证结果

- MoE 严格区分 `total_parameters` 与 `active_parameters`。
- Embedding / Reranker / Speech / Multimodal / Vision 不套用 Decoder KV Cache 公式。
- 缺少 `num_hidden_layers` / KV heads / head_dim / KV bytes 时明确拒绝。
- 额外多模态资源不被伪装成已计入。
- 未知模型类型降级为 warning + unknown，不编造结构。

## 6. 异常输入 A–J

| 编号 | 场景 | 实际行为 | 结果 |
|---|---|---|---|
| A | 只给模型名 | 列出缺失 concurrency/input/output；提出澄清问题 | 通过 |
| B | 只说 100 并发 | 仍要求输入输出 Token；不给确定性结论 | 通过 |
| C | 1000 人在线，无请求速率 | 明确 1000 在线用户 ≠ 1000 QPS；要求每用户频率 + 延迟 | 通过 |
| D | 硬件型号不存在 | `conflicts` 标注不在硬件数据库；规格/兼容性 unknown | 通过 |
| E | 显存与官方参数冲突 | 差异 >5% 标 conflict；以官方/已核验数据为准 | 通过 |
| F | 显存不足 | 输出 `memory_bound_accelerators`；提示多卡切分仍需 TP/PP/EP 验证 | 通过 |
| G | 国产卡 + TensorRT-LLM | 不会进入 accepted；无兼容记录 | 通过 |
| H | 极低延迟 + 高并发 + 最低成本 | 标不合理；预算 0 + SLA 冲突；要求实测 | 通过 |
| I | 无预算 | `cost` 留空；不编造价格；assumption 记录 | 通过 |
| J | 无可用服务器数量 | 节点数为理论建议；assumption 记录 | 通过 |

## 7. 真实负载模式

输入：

```text
short:   share=0.50, input=512,  output=128
normal:  share=0.30, input=2048, output=512
long:    share=0.15, input=8192, output=2048
agent:   share=0.05, input=32768, output=4096
```

加权平均：

- `avg_input_tokens = 3737.6`
- `avg_output_tokens = 729.6`

并发阶梯：10 / 50 / 100 / 200 / 500 / 1000。

验证输出吞吐随并发线性变化，但明确：

- 不等于 P50/P95/P99 实测。
- 不等于真实调度结果。
- 未模拟 Prefix Cache / Radix Cache。
- 未模拟优先级、抢占、排队。
- Agent 多轮共享前缀只有字段估算，不等于真实 RadixAttention 收益。

## 8. 推理引擎专项

已断言：

- vLLM：PagedAttention、Continuous Batching、Prefix Caching、Chunked Prefill。
- SGLang：RadixAttention、Prefix Reuse、Shared Prefix、Structured Generation。
- TensorRT-LLM：Kernel Fusion、FP8/FP4、CUDA Graph、In-flight Batching。
- LMDeploy：TurboMind、PyTorch backend、Model Compression。
- MindIE：MindIE Motor、PD Disaggregation、KV Cache scheduling、RAS。
- llama.cpp：GGUF、CPU/GPU hybrid、Low-bit quantization。
- MLX-LM：Apple Silicon Unified Memory。
- Triton：service_platform，不是专门 LLM Decode engine。
- Ollama：model_manager，不与 Runtime 同口径比性能。
- Transformers：framework/reference implementation，不是高并发 Serving 替代品。

## 9. 缺陷与修复记录

| ID | 缺陷/缺口 | 修复 | 复测 |
|---|---|---|---|
| R01 | 异常输入 A-J 没有统一校验 | 新增 `validate_request()` | A-J 通过 |
| R02 | 硬件型号不存在未检测 | 新增 `hardware_catalog` + `known_ids` 检查 | D 通过 |
| R03 | CLI requirements 只看 6 条硬件库 | 改读 `accelerator-catalog.yaml`（57 条） | CLI smoke / D 通过 |
| R04 | 混合负载只有等比例估算 | 新增 `calculate_mixed_workload()` | share 校验 + 加权 + concurrency ladder 通过 |
| R05 | 单卡显存不足只显示卡数 | 新增“单卡可用 < 总需求”警告 + TP/PP/EP 提示 | F 通过 |
| R06 | 多模态/Embedding 误用 KV 公式风险 | 新增 `model_type` + 拒绝路径 + warnings | complex-model 测试通过 |
| R07 | 国产组合未系统测试 | 13 个国产候选组合实际调用 | unknown 硬门槛被淘汰，不虚构支持 |
| R08 | 缺 Embedding/Reranker/Speech/Multimodal 候选 | 新增候选记录，明确不走生成式 LLM 公式 | 数据校验 + 复杂模型测试通过 |
| R09 | 量化输入校验不足 | `_quantization_ok()` 硬门槛；不支持格式淘汰 | `NOT_A_FORMAT` / Round 01 回归通过 |
| R10 | 原测试误把 llama.cpp 与 Ollama 当同类性能比较 | 修正断言：区分 Runtime 与 Management | 引擎分类测试通过 |

## 10. 回归结果

```text
npm test: PASS
validate-skill: OK
structure: PASS
tests/capacity:                         42 tests OK
tests/capacity-evaluation/round-01:     11 tests OK
tests/capacity-evaluation/round-02:      9 tests OK
tests/capacity-evaluation/regression:   12 tests OK
总计:                                    74 tests OK
```

## 11. 评分

| 维度 | 权重 | 得分 | 说明 |
|---|---:|---:|---|
| 计算准确性 | 20 | 18 | 公式和边界通过；特殊架构仍需实测 |
| 硬件知识库 | 15 | 13 | 57 条记录；绝大多数国产规格 D 级 |
| 引擎选型 | 15 | 13 | 硬门槛与场景推荐通过；无实测 Benchmark |
| 鲁棒性 | 15 | 13 | A-J、复杂模型、混合负载通过 |
| 性能评估 | 10 | 7 | 仅结构化预测，无 TTFT/TPOT/P95 实测 |
| 国产算力 | 10 | 8 | 候选覆盖完整，未实机验证 |
| 企业架构 | 10 | 6 | 多模型仅上界；BOM/TCO/拓扑留 Round 03 |
| 数据治理 | 5 | 5 | 来源、置信度、状态、过期检测 |
| **总计** | **100** | **85** | **通过第二轮门槛 85** |

## 12. 当前限制

- 国产硬件规格与适配多数为 `unknown / D / needs_review / needs_verification`。
- 没有可复现实测 Benchmark，因此性能分为中性值，不承诺 SLA。
- 没有对真实 H200/B200/Ascend 等硬件执行测试。
- 没有完成 BOM、CAPEX/OPEX、3 年 TCO。
- 没有完成节点级 N+1、故障切换演练、动态扩缩容和容灾恢复。
- 没有完成产品级 Skillshub 端到端调用复验。

## 13. 进入第三轮条件

- Round 01 全量回归通过。
- Round 02 全量回归通过。
- 阻断性缺陷：0。
- 分数：85 ≥ 85。
- 可进入 **Round 03 Production Acceptance**，重点验证多机集群、SLA、成本、Benchmark、国产化替代、BOM、风险、部署交付与数据治理。
