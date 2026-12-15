# 推理引擎与国产算力选型

> 证据：references/llm-capacity/DESIGN-V2.md、engines/engine-catalog.yaml、hardware/accelerator-catalog.yaml、compatibility/compatibility-matrix.yaml；审计 audit/llm-capacity-v2-audit.md。纯离线数据库查询与确定性评分；不启动推理服务、不执行压测（R7）。

## 1 适用版本
- 技能 ≥2.1.0。
- 平台兼容性当前基线为 0.10.0 / 0.10.0.3（0.9.3 为历史基线）；国产硬件生态多数为待核实。

## 2 操作环境
- Python ≥3.10 + PyYAML。
- `python3 scripts/llm_capacity_planner.py --help`。

## 3 风险等级
- **低（只读）**：数据库查询、兼容性校验、评分。
- **高**：据此采购或上线前未做实机验证；国产芯片与引擎版本组合变动快。

## 4 前置条件
1. 明确 model_id、accelerator_id、workload_type、quantization。
2. 先运行 `validate-ecosystem`，确认数据库无错误。
3. 对 confidence=D 或 production_status≠shipping 的设备，结果只能作为候选，不能作为采购结论。

## 5 需要检查的信息
- 模型：architecture、attention_type、支持量化、上下文。
- 硬件：device_type、production_status、runtime、confidence。
- 引擎：lifecycle_status、engine_type、支持硬件/模型/量化、版本配套。
- 兼容性：状态、evidence_url、tested_at、量化与并行策略。

## 6 具体操作
1. 查候选硬件：`... accelerators --workload inference --production-ready`
2. 查引擎清单：`... engines`
3. 查兼容矩阵：`... compatibility --accelerator <id>`
4. 智能选型：`... select-engine --model <id> --accelerator <id> --workload <type> --quantization <precision>`
5. 若返回 `recommended: null`，按 `rejected` 中的原因补数据或换硬件，禁止绕过硬门槛。
6. 把推荐结果与容量计算器输出合并：`plan` 算资源，`select-engine` 算运行时。

## 7 实际命令
```bash
python3 scripts/llm_capacity_planner.py validate-ecosystem --format json
python3 scripts/llm_capacity_planner.py accelerators --workload inference --production-ready
python3 scripts/llm_capacity_planner.py engines
python3 scripts/llm_capacity_planner.py compatibility --accelerator ascend-910c
python3 scripts/llm_capacity_planner.py select-engine \
  --model deepseek-v4.1-flash-1017 --accelerator ascend-910c \
  --workload agent --quantization BF16 --format markdown
```

## 8 预期结果
- 输出 recommended / alternatives / rejected / warnings。
- 所有 candidate 通过硬性兼容门槛；TGI 等 archived 引擎不进入候选。
- 无可复现实测 Benchmark 时性能分为中性，并明确警告。

## 9 验收标准
- [ ] `validate-ecosystem` errors=0。
- [ ] 推荐引擎有 evidence_url 与明确兼容状态。
- [ ] 未量产或 D 级设备已标注“候选/待核实”。
- [ ] 没有把性能或成本分数用于补偿不兼容。
- [ ] 未启动任何推理服务或压测。

## 10 失败处理
| 现象 | 处置 |
|---|---|
| `hardgate=compatibility_unknown` | 兼容矩阵缺记录；补官方来源后再评估，不手动放行 |
| `hardgate=all_rejected` | 查看 rejected 原因：量化不支持/生命周期归档/兼容状态不足 |
| 昇腾版本冲突 | 严格按 CANN/HDK/TorchNPU/Triton/sgl-kernel-npu 版本表组合 |
| 国产设备规格为空 | 保持 null + D 级；以厂商正式规格书补充，不猜 |
| 需要 SLA 数据 | 在独立测试环境按 benchmark 模板实测后回填 |

## 11 回滚步骤
- 本 runbook 不修改系统；如已把选型写入配置，撤销配置并保留评估报告。
- 若曾启动压测或服务变更，按 `runbooks/performance-tuning.md`、`runbooks/model-deploy.md` 回滚。

## 12 操作记录
| 时间 | 模型 | 硬件 | 场景 | 推荐引擎 | 硬门槛 | 置信度 | 是否触发变更 |
|---|---|---|---|---|---|---|---|
| | | | | | | | |
