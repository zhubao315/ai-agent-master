# ai-agent-master

<p align="center">
  <strong>AI Agent Platform Engineering & Operations Expert</strong><br>
  环境发现 · GPU/容量工程 · LLM Capacity Planner · 国产算力与引擎选型 · ModelOps · AgentOps · 沙箱扩展包 · 可观测性 · SRE · Agent 评测
</p>

**文档站（GitHub Pages）**：<https://zhubao315.github.io/ai-agent-master/>（Hugo + oink，由文档站仓库 `zhubao315/ai-agent` 构建；本仓库为独立技能仓库）。扩展包任务的权威文档见 [python-pptx](https://zhubao315.github.io/ai-agent-master/docs/deploy-ops/config/sandbox/python-pptx/) 与 [custom-packages](https://zhubao315.github.io/ai-agent-master/docs/deploy-ops/config/sandbox/custom-packages/)。

<p align="center">
  <img alt="Skill" src="https://img.shields.io/badge/skill-ai--agent--master%20v2.2.0-7c3aed?style=flat-square">
  <img alt="Platform" src="https://img.shields.io/badge/platform-AI--Agent%200.10.0-2563eb?style=flat-square">
  <img alt="License" src="https://img.shields.io/badge/license-Apache--2.0-6b7280?style=flat-square">
  <a href="https://github.com/zhubao315/ai-agent-master/releases/tag/skill-v2.2.0"><img alt="Release" src="https://img.shields.io/badge/release-skill--v2.2.0-2ea44f?style=flat-square"></a>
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
当前版本发布说明：[RELEASE-NOTES-V2.2.0.md](RELEASE-NOTES-V2.2.0.md) · [GitHub Release skill-v2.2.0](https://github.com/zhubao315/ai-agent-master/releases/tag/skill-v2.2.0)。

## 当前兼容版本

| 技能版本 | 平台版本 | 状态 | 依据 |
|---|---|---|---|
| **2.2.0** | **0.10.0 / 0.10.0.3** | `DOCUMENTED` | 平台升级 VERIFIED：`audit/platform-upgrade-0.10.0-20261214.md`；技能运行时在该平台版本上未复测 → PENDING |
| 1.x / 2.0 / 2.1 | 0.9.3 | VERIFIED（历史基线） | `audit/platform-audit.md`、`install-verification.md` |
| 任一 | 其它版本 | PENDING | 禁止高风险操作 |

运行前先核对 `manifest.yaml#compatibility` 与现场 `installed-state.json#productVersion`；版本不匹配时停止高风险操作。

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
| Sandbox Extension Packages | `skills/sandbox-packages.md` | `references/shared-software.md`、`runbooks/sandbox-packages.md`；在线文档 `python-pptx` / `custom-packages` |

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

- ✅ 原生 Skillshub 上传、逐字节读回、可发现、临时工作空间加载通过（0.9.3 历史证据，见 `install-verification.md`）。
- ✅ 平台 0.9.3 → 0.10.0 + 0.10.0.3 升级实机验证：数据库 021 → 022、`sandbox-execd` v2、ONLYOFFICE r8-fonts3 + r14、四服务健康，见 `audit/platform-upgrade-0.10.0-20261214.md`。
- ⚠️ 技能在 0.10.0 上的上传 / 发现 / 工作空间加载尚未复测 → `PENDING`，需授权后重跑 `install-verification.md`。
- ⚠️ Agent 实际调用仍 BLOCKED（模型上游不可达，非 Skill 缺陷）；恢复后需复验。

**真实调用复验规程（BLOCKED 解除条件，2026-12-15 立）**：

1. 恢复条件：模型上游端点可达（网络层 + 认证层均通过），由环境侧确认，非本仓可控。
2. 验证步骤：在授权环境完成一次端到端真实任务调用 → 记录请求/响应证据（脱敏）→ 更新本 README 与主站 Agent Registry 状态为 VERIFIED。
3. 红线：Skill 上传成功、结构校验成功 ≠ 真实任务成功；未取得第 2 步证据前，任何文档/页面不得表述为「已可调用」。
- ⚠️ 9090 为文档站，产品实例另有入口；仓库为独立技能仓库，不冒充产品源码仓库。
- ⚠️ 九个故障场景与真实评测指标均无授权环境 → `NOT_TESTED`；合成数据仅用于验证评分逻辑。

## 目录

```
SKILL.md（路由入口）/ manifest.yaml / VERSION / CHANGELOG.md
ENGINEERING_STANDARDS.md / CAPABILITY_MATRIX.md / RELEASE_NOTES.md / RELEASE-NOTES-V2.1.0.md / RELEASE-NOTES-V2.2.0.md / RELEASE_PLAN_v2.md
skills/      7 张模块路由卡
audit/       审计 + 容量升级审计 + v2 差距分析 + 0.10.0 升级审计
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
npm test                                             # 全量单测（validate + 结构 + 容量三轮/回归/红队）
```
