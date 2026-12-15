# ai-agent-master

<p align="center">
  <strong>AI Agent Platform Engineering & Operations Expert</strong><br>
  环境发现 · GPU/容量工程 · LLM Capacity Planner · 国产算力与引擎选型 · ModelOps · AgentOps · 可观测性 · SRE · Agent 评测
</p>

<p align="center">
  <img alt="Skill" src="https://img.shields.io/badge/skill-ai--agent--master%20v2.2.0-7c3aed?style=flat-square">
  <img alt="Platform" src="https://img.shields.io/badge/platform-AI--Agent%200.10.0-2563eb?style=flat-square">
  <img alt="License" src="https://img.shields.io/badge/license-Apache--2.0-6b7280?style=flat-square">
</p>

## 一条命令安装

```bash
npm install -g github:zhubao315/ai-agent-master#skill-v2.2.0
ai-agent-master                      # 安装/升级到 ~/.config/opencode/skills
ai-agent-master --check-only         # 只校验
ai-agent-master --dry-run            # 预演安装目标，不写入
ai-agent-master --uninstall          # 卸载
```

免安装运行：`npx github:zhubao315/ai-agent-master#skill-v2.2.0`
历史标签 `skill-v1.0.0`、`skill-v1.1.0`、`skill-v2.0.0`、`skill-v2.1.0` 保留；资产归档于 `releases/`，tag 不改写。

## 专业模块

| 模块 | 入口 | 主要产物 |
|---|---|---|
| Infrastructure Discovery | `skills/infrastructure-discovery.md` | `scripts/discovery/discover.py`、`examples/discovery-report.md` |
| GPU & Capacity Engineering | `skills/gpu-capacity.md` | `scripts/capacity/estimate.py`、`examples/capacity-report.md`、`scripts/llm_capacity_planner.py` |
| ModelOps | `skills/modelops.md` | `references/modelops.md`、`runbooks/modelops.md` |
| AgentOps | `skills/agentops.md` | `references/agentops.md`、`runbooks/agentops.md` |
| AI Observability | `skills/ai-observability.md` | `scripts/observability/probe.py`、`examples/observability-architecture.md` |
| SRE & Reliability | `skills/sre-reliability.md` | `references/reliability-engineering.md`、`runbooks/postmortem.md` |
| Agent Evaluation | `skills/agent-evaluation.md` | `evals/cases.json`、`evals/metrics.md`、`evals/runner.py` |

九场景故障诊断见 `runbooks/fault-scenarios.md`（全部 `NOT_TESTED`，无授权环境不伪造通过）。
工程标准见 `ENGINEERING_STANDARDS.md`；模块矩阵见 `CAPABILITY_MATRIX.md`；产物契约见 `schemas/artifacts.schema.json`。

## LLM Capacity Planner

本地大模型部署容量评估与算力规划专家，挂在 GPU & Capacity 下：

```text
模型识别 → 硬件选型 → 推理引擎 → 兼容性 → 显存/KV Cache → 并发 → 性能 → 集群 → 成本 → Benchmark
```

实际任务示例：

```text
50 个并发请求，70B 模型，BF16/FP8，输入 4K、输出 1K，NVIDIA H200 + vLLM，给出保守/推荐/生产方案。
比较 NVIDIA H200 / Ascend 910C / Kunlunxin P800 / Cambricon / Hygon / MetaX / Moore Threads，分析兼容性和迁移风险。
1000 并发混合负载，32B + 14B + Embedding + Reranker，如何做多模型共享集群和成本优化？
```

```bash
python3 scripts/llm_capacity_planner.py validate-data --format json
python3 scripts/llm_capacity_planner.py validate-ecosystem --format json
python3 scripts/llm_capacity_planner.py production-assessment \
  --model llama-3.1-70b --hardware h200-sxm --requests 50 \
  --input 4096 --output 1024 --precision BF16 --kv-dtype FP8 --format markdown
python3 scripts/llm_capacity_planner.py select-engine \
  --model llama-3.1-70b --accelerator h200-sxm --workload general_api --quantization FP8
python3 scripts/llm_capacity_planner.py domestic-comparison --model llama-3.1-70b
```

文档：`references/llm-capacity/DESIGN-V2.md`；Runbooks：`llm-capacity-assessment`、`llm-engine-selection`、`llm-production-acceptance`、`llm-benchmark-testing`；测试：`tests/capacity` + `tests/capacity-evaluation`（Round 01/02/03 + regression + Red Team）。

诚实边界：理论估算 ≠ Benchmark；官方/社区支持 ≠ 实机验证；未量产/unknown/D 级 ≠ production ready；无真实询价不输出采购价。

## 真实验证状态

- ✅ 原生 Skillshub 上传、逐字节读回、可发现、临时工作空间加载通过（历史证据，见 `install-verification.md`）。
- ⚠️ Agent 实际调用仍 BLOCKED（模型上游不可达，非 Skill 缺陷）；恢复后需复验。
- ⚠️ 9090 为文档站，产品实例另有入口；仓库为独立技能仓库，不冒充产品源码仓库。
- ⚠️ 九个故障场景与真实评测指标均无授权环境 → `NOT_TESTED`；合成数据仅用于验证评分逻辑。

## 目录

```
SKILL.md（路由入口）/ manifest.yaml / VERSION / CHANGELOG.md
ENGINEERING_STANDARDS.md / CAPABILITY_MATRIX.md / RELEASE_NOTES.md / RELEASE-NOTES-V2.1.0.md / RELEASE_PLAN_v2.md
skills/      7 张模块路由卡
audit/       审计 + 容量升级审计 + v2 差距分析
references/  专业参考 + references/llm-capacity/
runbooks/    标准操作流程（12 节结构）+ LLM Capacity runbooks
scripts/     采集器 + 21 项统一验证框架 + schema 校验 + llm_capacity/
tests/       结构/兼容/评测单测/故障场景状态表/验证报告 + capacity-evaluation/
schemas/     artifacts.schema.json
examples/    脱敏发现/容量/可观测性架构报告
evals/       12 条评测用例 + 指标口径 + 离线评分器
deploy/ bin/ 安装/卸载/验证与 one-command installer
dist/        发布资产 + SHA256SUMS；releases/ 历史资产
```

## 验证

```bash
python3 scripts/validate-skill/validate.py          # 21 项检查，状态输出
python3 tests/compatibility/test_compatibility.py   # 静态兼容性矩阵
python3 scripts/schemas/validate_artifacts.py        # 产物契约
python3 tests/evals/test_eval_harness.py            # 评分器逻辑（合成数据）
```
