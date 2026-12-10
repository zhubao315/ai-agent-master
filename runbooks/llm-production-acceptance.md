# 企业级生产验收与算力决策

> 证据：tests/capacity-evaluation/reports/ROUND-01-REPORT.md、ROUND-02-REPORT.md、ROUND-03-REPORT.md；references/llm-capacity/DESIGN-V2.md。纯离线容量与决策校验；不启动推理服务、不执行压测（R7）。

## 1 适用版本
- 技能 ≥2.1.0。
- 本 runbook 输出候选方案与验收计划，不宣称真实生产就绪。

## 2 操作环境
- Python ≥3.10 + PyYAML。
- `python3 scripts/llm_capacity_planner.py production-assessment ...`

## 3 风险等级
- **低（只读）**：生成方案、BOM、成本变量、风险与测试计划。
- **高**：采购、上线、国产化替代或承诺 SLA 前，必须真实 Benchmark、询价、兼容验证、容灾演练。

## 4 前置条件
1. 明确模型与版本、精度、上下文分布、并发口径、TTFT/TPOT/P95/P99 SLA。
2. 明确硬件型号、卡数、每节点卡数、CPU/内存/NVMe/网络/供电/制冷约束。
3. 明确成本范围、预算、采购周期、运维能力。
4. 对 `confidence=D`、`status=unknown/needs_verification`、无实测 Benchmark 的平台，只输出候选。

## 5 需要检查的信息
- 并发：同时生成请求、在线用户、QPS、峰值、突发、请求长度分布。
- 模型：Dense/MoE、总参数/激活参数、量化、上下文、多模态。
- 硬件：显存、带宽、互联、单机 8 卡、机柜、电力、制冷。
- 软件：Runtime、驱动、CANN/CUDA/ROCm、Engine 版本、算子、量化、TP/PP/DP/EP。
- 高可用：GPU 级 N+1、节点级 N+1、故障域、灰度、回滚、备份。

## 6 具体操作
1. 运行 `validate-data` + `validate-ecosystem` + `data-governance`。
2. `production-assessment` 生成 conservative / baseline / aggressive 三档。
3. `multi-model` 能力以 `plan_enterprise_multi_model()` 生成多模型保守初估（CLI 可用 `mixed-workload` 先算负载）。
4. `test-prod` 分离测试与生产环境。
5. `domestic-comparison` 生成 NVIDIA / 昇腾 / 昆仑芯 / 寒武纪 / 海光 / 沐曦 / 摩尔线程候选对比。
6. `cost` 输入真实价格；无价格不输出报价。
7. `benchmark-plan` 生成 Benchmark；实测回填前不打 Benchmark。

## 7 实际命令
```bash
python3 scripts/llm_capacity_planner.py production-assessment \
  --model llama-3.1-70b --hardware h200-sxm \
  --requests 50 --input 4096 --output 1024 \
  --precision BF16 --kv-dtype FP8 --per-node 8 --format markdown

python3 scripts/llm_capacity_planner.py test-prod \
  --model llama-3.1-70b --hardware h200-sxm \
  --production-requests 50 --test-requests 10 --format markdown

python3 scripts/llm_capacity_planner.py domestic-comparison \
  --model llama-3.1-70b --format markdown

python3 scripts/llm_capacity_planner.py cost \
  --accelerators 6 --accelerator-price 30000 --server-count 1 \
  --server-price 50000 --network-price 20000 --storage-price 30000 \
  --annual-opex 50000 --utilization 0.6 --format markdown

python3 scripts/llm_capacity_planner.py benchmark-plan --format yaml
python3 scripts/llm_capacity_planner.py data-governance --max-days 30
```

## 8 预期结果
- 需求、假设、缺失参数、模型、硬件、引擎兼容性。
- 权重、KV Cache、运行时、KV/吞吐/显存约束。
- TP/PP/DP/EP、节点数、8 卡整机拓扑、网络、存储、BOM。
- 成本仅输出调用方传入数字；无价格为 null。
- 风险、扩容、SLA 验证、回滚、运维要求。

## 9 验收标准
- [ ] 三轮测试与全量回归通过。
- [ ] 无虚构性能、规格、兼容性、价格。
- [ ] 关键计算可复现。
- [ ] 不确定项明确 `unknown / estimated / unverified`。
- [ ] Benchmark 可复现。
- [ ] 成本变量可参数化。
- [ ] 数据来源与过期状态可追溯。
- [ ] 未实机平台不标 production_ready。

## 10 失败处理
| 现象 | 处置 |
|---|---|
| `final_accelerators=null` | 缺实测吞吐/SLA；正确行为 |
| `production_ready=false` | `production_ready_candidate` 不等于真实验证；先 PoC + Benchmark |
| `production_ready_candidate=false` | 缺兼容、交付、置信度或引擎状态 |
| `capex=null` | 缺真实询价，不编造 |
| `UnsupportedAttention` | 模型特殊架构缺 `kv_cache_bytes_per_token` |
| 数据 `confidence=D` | 补官方来源或保持候选 |

## 11 回滚步骤
- 本 runbook 不修改生产系统；若已输出采购/上线建议，撤销建议并保留评估报告。
- 若已做 PoC/压测，按 `runbooks/rollback.md`、`runbooks/model-deploy.md` 恢复模型/配置。

## 12 操作记录
| 时间 | 模型 | 硬件 | 并发 | 方案 | 置信度 | 未知项 | 是否触发变更 |
|---|---|---|---|---|---|---|---|
| | | | | | | | |
