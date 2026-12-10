# LLM Capacity Engineering 子模块设计（llm-capacity-planner）

> 证据状态：代码推导（基于本仓库 `references/resource-assessment.md`、`gpu-management.md`、审计 `audit/llm-capacity-upgrade-audit.md`）｜待确认（模型/硬件/框架的动态数据由各 YAML 记录单独标注）｜不适用（现场压测与 AI 端到端调用，R7 / manifest BLOCKED）。
>
> 本设计仅描述 V1.1 的可交付边界；不得把理论估算写成 SLA 承诺。

## 1. 定位

在 `ai-agent-master` 内新增独立子模块 `llm-capacity-planner`，复用现有证据四分法、runbook 12 节模板、版本与发布链，不另建孤立技能。

解决的问题：给定模型、并发口径、输入输出长度、SLA 与算力平台，输出**显存下限、并发换算、加速器下界、节点/网络/存储初估、置信度与压测方案**。它不是 GPU 显存计算器，也不替代推理框架的实测基准。

## 2. 八层架构与当前实现状态

| 层 | 名称 | V1.1 状态 |
|---|---|---|
| 01 | 需求分析层 | CLI 参数：`--users/--rpm/--requests/--input/--output/--latency` |
| 02 | 模型数据库 | `models/model-catalog.yaml`；字段见 `schemas/model-fields.yaml` |
| 03 | 硬件数据库 | `hardware/hardware-catalog.yaml`；进口/国产同结构，规格逐条标源 |
| 04 | 推理引擎 | `frameworks/compatibility-matrix.yaml`；V1.1 建立最小矩阵，不自动判定可行性 |
| 05 | 性能基准库 | `benchmarks/`；V1.1 只定义模板，不内置未核实 Token/s |
| 06 | 容量计算引擎 | `scripts/llm_capacity/` 四个确定性计算器 + planner 编排 |
| 07 | 多平台方案比较 | planner 可对同一需求传入不同硬件重复运行；不做自动选型排名 |
| 08 | 交付报告 | CLI 支持 `json` / `yaml` / `markdown` 输出；标准场景见 `scenarios/standard-scenarios.yaml` |

## 3. 计算内核

### 3.1 ModelMemoryCalculator

- 公式：`weight_bytes = ceil(total_parameters * bits / 8)`，`total_bytes = weight_bytes + metadata_overhead`。
- Dense/MoE 均用 `total_parameters`；MoE `active_parameters` 仅用于每 Token 计算量，不减少权重存储。
- 精度：`FP32=32, BF16=16, FP16=16, FP8=8, INT8=8, INT4=4`；AWQ/GPTQ/GGUF 等必须给出 `weight_bytes_by_precision.<PRECISION>` 实测/官方字节数。
- 输出十进制 GB 与二进制 GiB，避免单位混淆。
- 不含运行时工作区、激活、通信缓冲与 KV Cache。

### 3.2 KVCacheCalculator

- 标准/GQA/MQA：`bytes_per_token = 2 × L × H_kv × D_h × dtype_bytes`；`M_KV = bytes_per_token × unique_tokens`。
- `prefix_tokens` 只减少唯一 Token 数：`unique = prefix + requests × (tokens_per_request - prefix)`；不等于框架一定复用前缀。
- MLA、hybrid、sliding window：必须提供 `kv_cache_bytes_per_token`；缺失则抛错，禁止套用标准公式。
- 输出仅理论下限；Block 表、对齐、预留由运行时 overhead 参数表达。

### 3.3 ConcurrencyCalculator

- `λ = online_users × requests_per_minute_per_user / 60`
- `Q_model = λ × model_share × calls_per_request × (1 + retry_rate)`
- `C = Q_model × W`（Little's Law）
- 直接给定 `active_requests_override` 时优先使用；始终警告「在线用户 ≠ 活跃请求 ≠ 同时 Decode 请求」。

### 3.4 CapacityPlanner

- `M_total = M_weights + M_KV + M_runtime + overhead`
- `M_usable = 单卡物理显存 × (1 - safety_fraction)`
- `N_memory = ceil(M_total / M_usable)`：仅显存下界。
- 只有提供实测 `decode_tps_per_accelerator` / `prefill_tps_per_accelerator` 时才计算吞吐约束；否则 `final_accelerators=null`，不承诺 SLA。
- `N_required = max(N_memory, N_throughput, N_prefill, N_latency)`；TP/PP/DP 与拓扑可行性不在 V1.1 自动判定。
- 节点数需 `accelerators_per_node`；否则留空并警告。
- 置信度取模型、硬件、性能输入中最弱一级：A > B > C > D。

## 4. 数据纪律

每条记录必须包含：

```yaml
source_url: ""
source_date: "YYYY-MM-DD"
last_verified: "YYYY-MM-DD"
confidence: A | B | C | D
status: verified | needs_verification | deprecated | unknown
```

置信度定义：

- A：官方规格或官方实测。
- B：可复现第三方实测。
- C：基于结构与公式的理论估算。
- D：未经验证的参考信息。

`confidence=A/B` 但 `source_url` 为空是数据校验错误；`confidence=D` 的记录可以入库，但计算结果整体封顶为 D。

## 5. 输入与输出

### 5.1 标准验收输入

```text
50 个同时活跃生成请求，70B BF16，输入 4096 Token，输出 1024 Token，vLLM 优先；
分别给出 NVIDIA 与国产算力方案。
```

必须先在需求摘要中确认「50 是同时生成请求还是在线用户」。若是后者，必须补充在线用户数、每用户请求频率和平均延迟。

### 5.2 输出结构（17 节，可裁剪为空值 + 警告）

1. 需求摘要
2. 模型信息
3. 工作负载假设
4. 计算过程
5. 显存分析
6. 并发分析
7. NVIDIA 方案
8. 国产算力方案
9. 硬件 BOM
10. 网络拓扑
11. 软件栈
12. 性能预测
13. SLA 验证方案
14. 成本估算
15. 风险分析
16. 扩容建议
17. 数据来源与可信等级

CLI 的 JSON 输出是以上结构的机器可读子集；Markdown 只是 YAML 包裹，便于人工阅读，不代表正式报告模板已完成。

## 6. 明确非目标（V1.1）

- 不下载模型权重、不启动推理服务、不执行压测（R7）。
- 不把厂商标称 FP16/FP8 峰值算力直接换算成 Token/s。
- 不自动承诺 TP/PP/DP 拓扑可行性；需框架实测。
- 不输出价格：CAPEX/OPEX/TCO 留空，等待实际询价或用户输入。
- 不修改 manifest 的 `agent_invocation: BLOCKED` 状态。

## 7. 分阶段路线

| 阶段 | 目标 | 本仓库状态 |
|---|---|---|
| V1.1 | 模型/硬件数据库 + 权重/KV/并发计算 + 数据校验 | 本次实施 |
| V1.2 | 50–1000 并发标准场景 + 多平台重复规划 | 部分（CLI 支持阶梯输入） |
| V1.3 | 推理框架兼容矩阵与硬件适配 | 最小矩阵 |
| V1.4 | Benchmark 校准与实机验证流程 | 模板，待实测 |
| V1.5 | 自动数据更新与变更审计 | 未实施 |
| V2.0 | BOM/拓扑/投资估算完整交付 | 未实施 |

## 8. 验收门禁

- 20+ 单元测试通过：精度表、MoE、GQA/MQA/MLA、Prefix Cache、Little's Law、显存下界、吞吐约束、置信度降级、缺数据拒绝。
- 数据校验脚本通过；所有 A/B 记录可追溯来源。
- `npm test` 包含容量测试且通过。
- `dist/SHA256SUMS` 与根目录文件一致。
- 任何未实测平台保持 D/C 置信度，不得写「已验证」。
