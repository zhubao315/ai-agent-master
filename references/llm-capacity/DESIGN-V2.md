# LLM Infrastructure Intelligence V1.2 设计

> 证据状态：代码推导（基于 V1.1 内核与本轮审计）｜待确认（国产硬件规格与引擎适配）｜不适用（实机 Benchmark）。
>
> 目标：从“容量计算”升级为“模型 × 硬件 × 引擎 × 版本 × 量化 × 业务负载”的联合评估。

## 1. 三大知识库

| 库 | 文件 | 用途 |
|---|---|---|
| Model Catalog | `models/model-catalog.yaml` | 模型结构、参数、量化、KV 适配器 |
| Accelerator Catalog | `hardware/accelerator-catalog.yaml` | 57 条国产/进口算力实体，分层建模 |
| Engine Catalog | `engines/engine-catalog.yaml` | 22 条引擎，区分类型与生命周期 |

辅助库：

- `compatibility/compatibility-matrix.yaml`：24 条硬件 × 引擎记录；版本 × 量化 × 并行策略按可核实数据补充。
- `benchmarks/benchmark-catalog.yaml`：实测性能，当前为空。
- `sources/update_sources_v2.yaml`：引擎/平台来源。
- `schemas/ecosystem-fields.yaml`：字段与评分权重规范。

## 2. 分层建模原则

- 单芯片、加速卡、板卡、服务器、超节点、CPU 底座使用不同 `device_type`。
- CPU 底座（龙芯/飞腾/鲲鹏/海光 CPU）不计入 GPU/NPU 加速卡。
- 图形 GPU（景嘉微等）默认不进入 LLM 推理候选。
- 未量产/规划中产品（M890、M100、950DT、AL128 等）保留记录但标记 `production_status` 与 `confidence=D`。

## 3. EngineSelector 硬门槛

按顺序执行：

1. 兼容矩阵中存在该 `accelerator_id` 与 `engine_id` 的记录。
2. 兼容状态 ∈ {official_supported, vendor_supported, community_supported}。
3. 引擎生命周期不为 archived / unknown。
4. 请求的量化格式在引擎支持列表内（或声明 `*`）。
5. 特殊模型结构（MLA / hybrid / ced_sparse）给出算子验证警告。

任一硬门槛不通过直接淘汰，不进入评分。

## 4. 评分模型

```text
Score = 0.30*Compatibility + 0.20*Performance + 0.20*Reliability
      + 0.15*Maintainability + 0.15*Cost + workload_hint_bonus
```

- Compatibility：official=5 / vendor=4 / community=3。
- Performance：有可复现实测=4，无实测=2（中性）并警告。
- Reliability：active=5 / maintenance=2 / archived=0 / unknown=1。
- Maintainability：OpenAI API 或成熟服务接口=5，否则=3。
- Cost：无价格输入=3（中性）。
- workload_hint_bonus：业务场景命中引擎推荐定位时 +1。

未知项不得按满分计。无 Benchmark 不代表性能好。

## 5. 场景到引擎的默认倾向

| 场景 | 首选验证方向 |
|---|---|
| NVIDIA 通用 API | vLLM，备选 SGLang / TensorRT-LLM |
| NVIDIA 高吞吐/低延迟 | TensorRT-LLM |
| Agent / 多轮共享前缀 | SGLang |
| 昇腾生产/PD 分离 | MindIE + vLLM-Ascend |
| 昇腾 Agent | SGLang Ascend（严格版本表） |
| 寒武纪 | MagicMind / MLU SDK |
| 昆仑芯 / 平头哥 / 沐曦 / 摩尔线程 / 壁仞 / 燧原 / 天数 | 厂商原生 Runtime 优先，社区适配需单独验证 |
| 算能 | Sophon SDK / TPU-MLIR |
| CPU / 本地开发 | llama.cpp / Ollama |
| Apple Silicon | MLX-LM |
| 移动/WebGPU | MLC-LLM |

## 6. CLI

```bash
python3 scripts/llm_capacity_planner.py validate-ecosystem --format json
python3 scripts/llm_capacity_planner.py accelerators --workload inference --production-ready
python3 scripts/llm_capacity_planner.py engines
python3 scripts/llm_capacity_planner.py compatibility --accelerator ascend-910c
python3 scripts/llm_capacity_planner.py select-engine \
  --model deepseek-v4.1-flash-1017 \
  --accelerator ascend-910c \
  --workload agent \
  --quantization BF16 \
  --format markdown
```

## 7. 验收标准

- 74 个测试全部通过（Round 01 + Round 02 + regression + core）。
- `validate-ecosystem` 无错误。
- 兼容状态硬门槛测试通过：TGI 归档被淘汰、未知加速器被淘汰、不支持量化被淘汰。
- 场景测试通过：H200 通用 API 推荐 vLLM/SGLang；昇腾 Agent 推荐 SGLang Ascend。
- 未实测平台不得写 Token/s 或 SLA。

## 8. 后续阶段

- V1.3：自动更新脚本 + PR 审核。
- V1.4：Benchmark 回填与性能校准。
- V2.0：BOM/网络拓扑/TCO、反向容量评估、多模型混合部署。
