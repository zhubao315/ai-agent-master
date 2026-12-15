# 本地大模型容量评估

> 证据：references/llm-capacity/DESIGN.md、formulas/capacity-formulas.md、models/model-catalog.yaml、hardware/hardware-catalog.yaml、frameworks/compatibility-matrix.yaml、sources/update_sources.yaml；审计 audit/llm-capacity-upgrade-audit.md。纯离线计算；R7 禁止在现机启动推理负载压测。

## 1 适用版本
- 技能 ≥2.1.0；平台兼容性当前基线为 0.10.0 / 0.10.0.3（0.9.3 为历史基线，容量估算结论沿用），其它版本只作推断。

## 2 操作环境
- Python ≥3.10，项目 PyYAML 依赖；`python3 scripts/llm_capacity_planner.py --help`。
- 数据目录：`references/llm-capacity/`；不读取密钥、不访问生产模型服务。

## 3 风险等级
- **低（只读）**：本地公式计算与数据校验。
- **中/高**：任何压测、模型切换、服务重启、采购决策——不在本 runbook 授权范围，须另行审批。

## 4 前置条件
1. 明确并发口径：在线用户数、请求频率、平均延迟，或直接给出同时活跃生成请求数。
2. 明确模型：model_id、精度、输入/输出 Token；优先提供官方 config.json 与实际权重字节数。
3. 明确硬件：单卡显存、加速器数量、互联与每节点卡数；未核实规格按 D 级处理。
4. 数据校验先通过：`python3 scripts/llm_capacity_planner.py validate-data --format json`。

## 5 需要检查的信息
- 模型：architecture、total_parameters、num_hidden_layers、num_key_value_heads、head_dim、attention_type、max_position_embeddings。
- 工作负载：QPS/在线用户、峰值并发、输入/输出长度、TTFT/TPOT 目标、上下文长度、Prefix Cache 假设。
- 硬件：显存、带宽、互联、节点卡数、功耗；框架与驱动版本。
- 所有缺失项必须列为“待确认”，不得用推测值补齐。

## 6 具体操作
1. 校验数据：`python3 scripts/llm_capacity_planner.py validate-data --format json`
2. 计算权重：`... memory --model <id> --precision BF16`
3. 计算 KV：`... kv --model <id> --input 4096 --output 1024 --requests 50`
4. 换算并发：`... concurrency --users 1000 --rpm 3 --latency 30 --input 4096 --output 1024`
5. 生成方案：`... plan --model <id> --hardware <id> --requests 50 --input 4096 --output 1024 --per-node 8 --format markdown`
6. 有可信 Benchmark 时追加 `--decode-tps-per-accelerator` / `--prefill-tps-per-accelerator`；否则保留 `final_accelerators=null`。
7. 同一需求分别用 NVIDIA 与国产硬件 ID 运行，形成并列方案；不得跨不同口径比较 Token/s。

## 7 实际命令
```bash
python3 scripts/llm_capacity_planner.py validate-data --format json
python3 scripts/llm_capacity_planner.py models
python3 scripts/llm_capacity_planner.py hardware
python3 scripts/llm_capacity_planner.py memory --model llama-3.1-8b --precision BF16
python3 scripts/llm_capacity_planner.py kv --model llama-3.1-8b --input 4096 --output 1024 --requests 50
python3 scripts/llm_capacity_planner.py plan --model llama-3.1-8b --hardware h200-sxm \
  --requests 50 --input 4096 --output 1024 --per-node 8 --format markdown
```

## 8 预期结果
- 输出含权重 GB/GiB、KV Cache、显存下界、并发换算、置信度与 warnings。
- 缺模型结构或实测吞吐时明确拒绝/留空，而不是给出“精确卡数”。
- 每个硬件/框架记录带 source_url、last_verified、confidence、status。

## 9 验收标准
- [ ] 已确认“50 并发”是同时生成请求还是在线用户。
- [ ] `validate-data` 无错误；A/B 记录均可追溯来源。
- [ ] 输出列出前提、公式、置信度与未知项。
- [ ] 未实测平台未写 Token/s 或 SLA 承诺。
- [ ] 未启动任何推理负载或压测（R7）。

## 10 失败处理
| 现象 | 处置 |
|---|---|
| `UnsupportedAttention` | 模型为 MLA/hybrid 且缺 `kv_cache_bytes_per_token`；补官方/实测值，不套普通公式 |
| `UnsupportedPrecision` | 补 `weight_bytes_by_precision.<PRECISION>` 或使用标准精度名 |
| `final_accelerators=null` | 缺实测吞吐；这是正确行为，不是错误 |
| 数据校验失败 | 补 source_url 或降低 confidence 至 D |
| 需要 SLA 结论 | 在独立测试环境按 benchmark 模板实测后回填 |

## 11 回滚步骤
- 本 runbook 不修改系统；如已把估算写入配置，撤销该配置并保留报告作为历史记录。
- 若曾启动压测或模型切换，按 `runbooks/performance-tuning.md`、`runbooks/model-deploy.md` 的回滚步骤执行。

## 12 操作记录
| 时间 | 模型 | 硬件 | 并发口径 | 结果置信度 | 未知项 | 是否触发变更 |
|---|---|---|---|---|---|---|
| | | | | | | |
