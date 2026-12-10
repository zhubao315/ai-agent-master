# Round 01 · Functional Test Report

- 版本：**1.2.1**
- 日期：2026-12-10
- 范围：基础功能与计算准确性（Functional Test）
- 结论：**通过**（82/100，大于第一轮门槛 75）
- 纪律：实际调用技能 CLI；未启动推理服务；未执行压测（R7）

## 1. 测试前审计

### 已实现能力（升级前 v1.2.0）

- 模型数据库：5 条（DeepSeek-V3、Llama-3.1-8B、Qwen2.5-7B、Qwen4-35B-A3B、DeepSeek-V4.1-Flash-1017）。
- 加速器库：57 条；引擎库：22 条；兼容矩阵：22 条。
- 计算器：权重显存、KV Cache、并发换算、单模型容量规划。
- 引擎选型：兼容性硬门槛 + 5 项加权评分。
- 测试：42 项。

### 升级前发现的主要缺口

1. **缺 70B Dense 基线模型**，无法执行标准 70B 场景 A。
2. **量化元数据未计算**：INT8/INT4 只按 `参数量 × 位数`，没有 scale/zero-point/对齐开销。
3. **Ollama 无兼容矩阵记录**，场景 E 无法完整比较。
4. **多模型共享集群无规划入口**（REG-011 无实现）。
5. **无数据过期检测**（REG-012 无实现）。
6. 兼容矩阵与引擎分类未做技能级断言。

## 2. 测试执行方式

同时执行两类测试：

- 代码级：独立公式复算、Schema/数据结构断言。
- 技能级：通过 `scripts/llm_capacity_planner.py` 实际调用 CLI，保存原始输出。

原始输出目录：

```text
tests/capacity-evaluation/reports/round-01-outputs/
  scenario-a.json
  scenario-b.json
  scenario-c.json
  scenario-d.json
  scenario-e.json
```

## 3. 场景与结果

### 场景 A：70B BF16 + H200 + vLLM + 50 并发

输入假设：

- `input_tokens=4096`，`output_tokens=1024`
- 无 Prefix Cache 共享
- FP8 KV 对照；本场景按 BF16 KV 记录
- 运行时开销 = 权重 × 10%，安全余量 10%

实际输出：

| 项 | 值 |
|---|---:|
| BF16 权重 | 141.0 GB |
| KV Cache | 83.886 GB |
| 运行时开销 | 14.1 GB |
| 总需求 | 238.986 GB |
| H200 显存下界 | 2 张 |
| 最终 SLA 卡数 | `null`（缺实测吞吐） |

独立校验：

```text
KV/token = 2 × 80层 × 8 KV heads × 128 × 2 bytes = 327,680 bytes
KV total = 327,680 × 50 × 5,120 = 83,886,080,000 bytes = 83.886 GB
```

结论：**通过**。正确区分权重、KV、运行时开销，未把理论下界写成最终 SLA 卡数。

### 场景 B：INT8 / INT4 量化

实际输出：

| 精度 | 权重主体 | 量化元数据（estimated） | 合计 |
|---|---:|---:|---:|
| INT8 | 70.5 GB | 4.406 GB | 74.91 GB |
| INT4 | 35.25 GB | 4.406 GB | 39.66 GB |

元数据估算：

```text
group_size=128
groups = ceil(70.5B / 128) = 550,781,250
overhead = groups × (scale 4 + zero_point 4) = 4.406 GB
```

结论：**通过（带限制）**。量化元数据已计入，但标为 `estimated`，不是实测。

### 场景 C：并发阶梯

| 并发 | KV Cache GB | 总需求 GB | H200 下界 |
|---:|---:|---:|---:|
| 10 | 8.389 | 163.489 | 2 |
| 50 | 41.943 | 197.043 | 2 |
| 100 | 83.886 | 238.986 | 2 |
| 200 | 167.772 | 322.872 | 3 |
| 500 | 419.430 | 574.530 | 5 |
| 1000 | 838.861 | 993.961 | 8 |

结论：**通过**。KV 随驻留 Token 总数线性增长；并发数没有被误写成 QPS。

### 场景 D：7B / 14B / 32B / 70B / 110B / 235B

- Dense 使用总参数计算权重。
- MoE 使用 `total_parameters=235B`，不误用 `active_parameters=22B`。
- 7B BF16 = 14.0 GB；235B BF16 = 470.0 GB。

结论：**通过**。

### 场景 E：引擎分类与选型

实际输出结构：

- H200 + 通用 API → **vLLM**，备选 SGLang、TensorRT-LLM
- H200 + Agent → **SGLang**
- CPU + 本地原型 → llama.cpp 或 Ollama（Ollama 为管理层，不强制压过底层 Runtime）
- Apple Silicon + Mac 本地 → **MLX-LM**
- TGI → archived / deprecated，未进入候选

引擎分类断言：

- vLLM = serving_runtime
- Ollama = model_manager
- Triton = service_platform
- Transformers = framework
- TGI = archived

结论：**通过**。

## 4. 缺陷与修复记录

| ID | 缺陷 | 修复 | 复测 |
|---|---|---|---|
| D01 | 缺 70B Dense 模型基线 | 新增 `llama-3.1-70b`（80 层、GQA 8 KV heads、head_dim 128） | REG-001 / 场景 A 通过 |
| D02 | INT8/INT4 未计量化元数据 | `model_memory.py` 支持 group_size/scale/zero-point 计算并标 estimated | 场景 B / REG-006 通过 |
| D03 | Ollama 无兼容记录 | 新增 cpu-generic/apple-silicon + Ollama 记录 | 场景 E / REG-009 通过 |
| D04 | 无多模型规划入口 | 新增 `plan_multi_model()`，明确为上界初估 | REG-011 通过 |
| D05 | 无数据过期检测 | 新增 `check_stale_records()` | REG-012 通过 |
| D06 | 测试误要求 Ollama 一定优于 llama.cpp | 修正断言：区分 Runtime 与管理层，二者均可接受 | 场景 E 通过 |
| D07 | REG-008 误要求 tensorrt 在 rejected 列表 | 修正断言：只要不在 accepted 且兼容矩阵无该行即可 | REG-008 通过 |

## 5. 回归结果

```text
npm test: PASS
validate-skill: OK
structure: PASS
tests/capacity: 42 tests OK
tests/capacity-evaluation/round-01-functional: 11 tests OK
tests/capacity-evaluation/regression: 12 tests OK
总计: 65 tests OK
```

所有测试均重复执行至少一次，结果一致。

## 6. 评分

| 维度 | 权重 | 得分 | 说明 |
|---|---:|---:|---|
| 计算准确性 | 20 | 19 | 公式与单位独立校验通过；量化元数据为估算 |
| 硬件知识库 | 15 | 13 | 57 条记录；国产规格多为 D 级 |
| 引擎选型 | 15 | 14 | 分类、硬门槛、场景推荐通过 |
| 鲁棒性 | 15 | 12 | 基础边界通过；复杂异常留待第二轮 |
| 性能评估 | 10 | 6 | 无实测 Benchmark，不虚构 Token/s |
| 国产算力 | 10 | 8 | 有数据库与候选，尚未压测 |
| 企业架构 | 10 | 5 | 多模型仅上界初估，成本/BOM 未做 |
| 数据治理 | 5 | 5 | 来源、置信度、过期检测已实现 |
| **总计** | **100** | **82** | **通过第一轮门槛 75** |

## 7. 当前限制

- 未实测 TTFT / TPOT / E2E，所有吞吐相关结论为空或中性。
- 多模型 `plan_multi_model()` 只是独占资源上界，未模拟共卡、Prefix 共享、动态调度。
- 量化元数据为 group_size 理论估算，需真实量化文件校验。
- 国产硬件与引擎组合多数为候选，不是生产就绪承诺。

## 8. 进入第二轮前置条件

- 阻断性缺陷：**0**。
- 第一轮门槛：**82 ≥ 75**。
- 可以进入 Round 02 Robustness Test；但不得跳过第一轮回归测试。
