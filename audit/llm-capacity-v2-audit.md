# LLM Capacity Planner V1.2 生态升级审计报告

> 证据状态：已验证（仓库基线 `7606897`，2026-12-10 只读审计与外部状态核验）｜代码推导（新增数据/筛选/评分逻辑）｜待确认（绝大多数国产芯片规格、引擎版本支持矩阵）｜不适用（实机压测，R7）。
>
> 本次是 V1.1 的能力扩展，不重写原有容量计算内核。

## 1. 升级前基线

- V1.1 已包含：模型库 5 条、硬件库 6 条、框架库 4 条、来源 15 条；四个确定性计算器 + CLI + 24 测试。
- 原 `frameworks/compatibility-matrix.yaml` 仅 4 条引擎记录，无硬件×引擎×版本×量化×并行的联合矩阵。
- 原 `hardware/hardware-catalog.yaml` 只覆盖 6 个已知加速器；国产算力仅在说明文档中提及。
- `npm test` 基线 24 测试通过；`dist/SHA256SUMS` 3/3 OK。

## 2. 外部核验结论

| 项 | 结论 | 置信度 |
|---|---|---|
| TGI | 2025-12-11 维护模式，2026-03-21 GitHub 仓库归档只读；官方推荐迁移 vLLM/SGLang/llama.cpp/MLX | A |
| vLLM | 主项目支持 CUDA、AMD ROCm、Intel XPU、CPU；Apple Silicon 通过 vLLM-Metal 插件；第三方硬件通过 hardware plugins，不等于原生支持 | A |
| SGLang | 官方平台页覆盖 NVIDIA、AMD、Ascend、CPU、TPU、XPU、Moore Threads、Cambricon MLU | A |
| SGLang Ascend | CANN 9.2.0 / HDK 26.2.0 / TorchNPU 2.13.0 / Triton 3.6.0 / sgl-kernel-npu 2026.11.0.post17 严格版本配套；950PR/DT 需 950 专用 kernel 包 | A |
| MindIE Motor 3.2.0 | 配套 MindCluster 26.2.0、vLLM v0.30.0、vLLM-Ascend releases/v0.30.0；新增 SGLang 后端与 PD 分离 | A |
| 昇腾 950PR | 官方明确 Prefill 定位、128GB / 1.6TB/s | A |
| 昇腾 950DT | 官方列出型号但未公布 144GB / 4TB/s；Decode 定位仅第三方口径 | D |

## 3. 关键缺口

1. 国产芯片、板卡、服务器、超节点、CPU 底座混在同一层，无法做硬件与引擎的联合判断。
2. 引擎被当作同类对照表；事实上 Serving Runtime、服务平台、模型管理、编译工具链、框架不是同层软件。
3. 没有版本兼容数据库：CANN / vLLM-Ascend / PyTorch / 驱动版本组合无法校验。
4. 没有 Benchmark 库，无法区分“能跑”与“能稳定生产”。
5. 没有 EngineSelector，容量计算与引擎选型脱节。
6. 未量产/规划中产品容易被误当成可采购设备。

## 4. 实施边界（V1.2）

已落地：

- `references/llm-capacity/hardware/accelerator-catalog.yaml`：57 条记录，覆盖 NVIDIA/AMD、华为、寒武纪、昆仑芯、平头哥、海光、沐曦、摩尔线程、壁仞、燧原、天数、算能、景嘉微及其其他厂商。
- `references/llm-capacity/engines/engine-catalog.yaml`：22 条引擎记录，区分类型与生命周期。
- `references/llm-capacity/compatibility/compatibility-matrix.yaml`：22 条硬件×引擎记录，7 种兼容状态。
- `references/llm-capacity/benchmarks/benchmark-catalog.yaml`：空库 + 强制字段规范，拒绝无来源性能数据。
- `scripts/llm_capacity/accelerator_selector.py`：按 workload/厂商/交付状态筛选，CPU 底座与图形 GPU 默认排除。
- `scripts/llm_capacity/engine_selector.py`：硬门槛 + 加权评分，兼容不通过直接淘汰。
- CLI：`accelerators`、`engines`、`compatibility`、`select-engine`、`validate-ecosystem`。
- 新增 18 个测试，累计 42 个测试。

未落地（后续阶段）：

- BOM、投资估算、TCO。
- 自动数据更新脚本与 PR 流水线。
- 实机 Benchmark 回填。
- 集群拓扑自动生成、多模型混合部署、反向容量评估。

## 5. 数据纪律

- 所有未核实规格留空/null，confidence=D，status=unknown 或 needs_verification。
- CPU 底座不得计入 GPU/NPU 加速卡；图形 GPU 默认排除在 LLM 推理候选之外。
- 单芯片、板卡、服务器、超节点分开建模。
- 理论峰值、厂商标称、实测性能分字段；训练与推理性能分开。
- 兼容状态 `experimental/planned/unsupported/unknown` 为硬门槛淘汰，不允许性能或成本补偿。

## 6. 风险

- 绝大多数国产芯片规格和引擎适配仍为 D 级，数据库是候选知识库，不是采购结论。
- 国产引擎版本变化频繁，尤其 CANN / vLLM-Ascend / SGLang NPU kernel，必须按版本表组合。
- 无实测 Benchmark 时 EngineSelector 的性能分为中性值，不能据此承诺 SLA。
- R7 不变：不在现机启动新推理负载压测。
