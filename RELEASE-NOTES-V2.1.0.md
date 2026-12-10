# AI Agent Master v2.1.0 — LLM Capacity Planner & AgentOps Upgrade

- 发布日期：2026-12-10
- 版本类型：MINOR（新增向后兼容能力；不破坏 v2.0.0 既有能力）
- 基线：`skill-v2.0.0`
- Tag 目标：`skill-v2.1.0`

## 一、发布概述

本版本把本地大模型部署容量评估正式升级为 `LLM Capacity Planner`：

**模型识别 → 硬件选型 → 推理引擎选型 → 兼容性验证 → 显存计算 → KV Cache → 并发 → 性能 → 集群 → 成本 → 部署方案 → Benchmark 校准**

核心交付：`references/llm-capacity/`、`scripts/llm_capacity/`、`scripts/llm_capacity_planner.py`、4 份 runbook、三轮 + Red Team + regression 测试报告、国产算力与引擎生态数据库。

## 二、核心升级

### Added

- 权重显存、KV Cache、并发、容量、多模型、测试生产、成本/TCO、Benchmark。
- BF16/FP16/FP32、FP8、INT8、INT4；量化元数据；MoE total vs active；GQA/MQA/MLA/hybrid。
- H200/H100/B200、RTX4090、Ascend、Cambricon、Kunlunxin、Hygon、MetaX、Moore Threads 等候选。
- 国产算力分类与引擎兼容矩阵；硬门槛 + 评分；不猜规格、不猜性能、不猜价格。
- `production_ready_candidate` vs `real_machine_verified` vs `production_ready`。
- `check_data_governance`、stale/source/conflict checks、version diff、update report。
- CLI：`memory` `kv` `concurrency` `plan` `mixed-workload` `requirements` `accelerators` `engines` `compatibility` `select-engine` `validate-data` `validate-ecosystem` `production-assessment` `test-prod` `domestic-comparison` `cost` `benchmark-plan` `data-governance`。

### Improved

- `SKILL.md` 仍是 7 模块路由，新增能力挂在 GPU & Capacity，不扩膨。
- `CAPABILITY_MATRIX.md` 增加触发、证据、测试、验收。
- 与 v2.0.0 `scripts/capacity/estimate.py` 并存；不重写原有能力。

### Fixed

- 明确 50 并发 ≠ 50 QPS ≠ 50 在线用户。
- 明确 50 并发不足以唯一确定硬件，需要到达率、长度分布、SLA。
- 明确单芯片/板卡/服务器/超节点、CPU 底座、图形 GPU 边界。
- 明确 vLLM / SGLang / Ollama / Triton / Transformers 不是同类产品。
- 明确未量产、unknown、D 级、archived 不可作为 production ready。
- 明确多卡显存不代表任意模型可运行；TP/PP/DP/EP 需框架与拓扑验证。

## 三、测试证据

```text
Round 01 Functional:      11 tests PASS
Round 02 Robustness:       9 tests PASS
Round 03 Production:       9 tests PASS
Long-term regression:     12 tests PASS
Core capacity tests:      42 tests PASS
Capacity subtotal:        83 tests PASS
Red Team:                 10 tests PASS
Capacity total:           93 tests PASS
```

- `ROUND-01-REPORT.md`
- `ROUND-02-REPORT.md`
- `ROUND-03-REPORT.md`
- `FINAL-ACCEPTANCE-REPORT.md`
- `RED-TEAM-REPORT.md`（10 项反向测试）
- v2.0.0 baseline: `FAIL=0`；BLOCKED/NOT_TESTED 保留，不改写为 PASS

## 四、安装

```bash
npm install -g github:zhubao315/ai-agent-master#skill-v2.1.0
```

安装后：

```bash
python3 scripts/llm_capacity_planner.py validate-data --format json
python3 scripts/llm_capacity_planner.py validate-ecosystem --format json
python3 scripts/llm_capacity_planner.py production-assessment \
  --model llama-3.1-70b --hardware h200-sxm --requests 50 \
  --input 4096 --output 1024 --precision BF16 --kv-dtype FP8
```

## 五、验证

```bash
python3 scripts/validate-skill/validate.py
python3 tests/structure/test_structure.py
python3 -m unittest discover -s tests/capacity -p 'test_*.py'
python3 -m unittest discover -s tests/capacity-evaluation/round-01-functional -p 'test_*.py'
python3 -m unittest discover -s tests/capacity-evaluation/round-02-robustness -p 'test_*.py'
python3 -m unittest discover -s tests/capacity-evaluation/round-03-production -p 'test_*.py'
python3 -m unittest discover -s tests/capacity-evaluation/regression -p 'test_*.py'
python3 -m unittest discover -s tests/capacity-evaluation/red-team -p 'test_*.py'
(cd dist && sha256sum -c SHA256SUMS)
sha256sum -c SHA256SUMS
```

## 六、兼容性

| Skill | Platform | Status |
|---|---|---|
| 2.1.0 | 0.9.3 | VERIFIED baseline preserved; no new production operation |
| 2.1.0 | other versions | PENDING |

## 七、回滚

```bash
npm install -g github:zhubao315/ai-agent-master#skill-v2.0.0
```

不改写 `skill-v1.0.0` / `skill-v1.1.0` / `skill-v2.0.0`。

## 八、已知限制

- `agent_invocation` BLOCKED。
- 真实 Benchmark / BOM price / real_machine_verified / production_ready 待实机与询价。
- 国产硬件大多数 confidence=D；引擎适配需厂商/版本/模型/量化精确验证。
- 自动数据更新未完全自动化。
- 真实多机、N+1、容灾、Scenario acceptance NOT_TESTED。
- RAG/向量库 NOT_APPLICABLE；无产品后端源码。
