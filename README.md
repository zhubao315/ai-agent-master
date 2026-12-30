# ai-agent-master

<p align="center">
  <strong>AI Agent Platform Engineering & Operations Expert</strong><br>
  环境发现 · GPU/容量工程 · LLM Capacity Planner · 国产算力与引擎选型 · ModelOps · AgentOps · 沙箱扩展包 · 可观测性 · SRE · Agent 评测
</p>

**文档站（GitHub Pages）**：<https://zhubao315.github.io/ai-agent-master/>（Hugo + oink，由文档站仓库 `zhubao315/ai-agent` 构建；本仓库为独立技能仓库）。扩展包任务的权威文档见 [python-pptx](https://zhubao315.github.io/ai-agent-master/deploy-ops/config/sandbox/python-pptx/) 与 [custom-packages](https://zhubao315.github.io/ai-agent-master/deploy-ops/config/sandbox/custom-packages/)。

<p align="center">
  <img alt="Skill" src="https://img.shields.io/badge/skill-ai--agent--master%200.10.4.1-7c3aed?style=flat-square">
  <img alt="Platform" src="https://img.shields.io/badge/platform-AI--Agent%200.10.4.1-2563eb?style=flat-square">
  <img alt="License" src="https://img.shields.io/badge/license-Apache--2.0-6b7280?style=flat-square">
  <a href="https://github.com/zhubao315/ai-agent-master/releases/tag/skill-v0.10.4.1"><img alt="Release" src="https://img.shields.io/badge/release-skill--v0.10.4.1-2ea44f?style=flat-square"></a>
</p>

## 一条命令安装

```bash
npm install -g github:zhubao315/ai-agent-master#skill-v0.10.4.1
ai-agent-master                      # 安装/升级到 ~/.config/opencode/skills
ai-agent-master --check-only         # 只校验
ai-agent-master --dry-run            # 预演安装目标，不写入
ai-agent-master --uninstall          # 卸载
```

免安装运行：`npx github:zhubao315/ai-agent-master#skill-v0.10.4.1`
**版本策略**：自 0.10.3 起技能版本跟随 AI-Agent 平台版本同号（`manifest.yaml#version_policy: follow-agent-version`），后续平台发版时同步升号并发布 `skill-v<platform-version>`。
历史标签 `skill-v1.0.0`、`skill-v1.1.0`、`skill-v2.0.0`、`skill-v2.1.0`、`skill-v2.2.1`、`skill-v2.3.0`、`skill-v2.3.1`、`skill-v0.10.3` 保留；资产归档于 `releases/`，tag 不改写（2.4.0 与 0.10.3-r2/r3/r4 中间标签已由对应正式版本替换）。
当前版本发布说明：[CHANGELOG.md](CHANGELOG.md) · [GitHub Release skill-v0.10.4.1](https://github.com/zhubao315/ai-agent-master/releases/tag/skill-v0.10.4.1)。

## 当前兼容版本

| 技能版本 | 平台版本 | 状态 | 依据 |
|---|---|---|---|
| **0.10.4.1** | **0.10.4 / 0.10.4.1**（DB 026 / ONLYOFFICE 10.0.0 r19-fonts3 / Deploy 0.6.28 / Image 0.5.65） | `VERIFIED` | `audit/platform-upgrade-0.10.4.1-20261230.md`（verify **22/22**、强制 HS256 JWT、8443 白名单、`ai-agent-office-net` 隔离、旧 9.4.0 干净重建、cli.json 0.2.57）；`install-verification.md` |
| 0.10.3 | 0.10.3 | VERIFIED（历史基线） | `audit/platform-upgrade-0.10.3-20261223.md`（verify 20/20、r17/r19 并存） |
| 2.4.0 / 2.3.1 / 2.3.0 / 2.2.1 | 0.10.0 / 0.10.1 / 0.10.1.1 | VERIFIED / DOCUMENTED（历史基线） | `install-verification.md`、`audit/platform-upgrade-0.10.1.1-20261220.md` |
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

- ✅ 平台 0.10.3 → **0.10.4 → 0.10.4.1** 安全大版本实机验证：ONLYOFFICE 9.4.0（公网暴露、OOM 退出）→ 10.0.0 + 强制 HS256 JWT + 8443 严格白名单 + `ai-agent-office-net` 隔离 + 旧 9.4.0 卷干净重建；`verify --scope all` **22/22**（含 `onlyoffice.jwt` 与 7 条安全边界）、DB 026 不变、AllFonts 基线一致、cli.json 0.2.57，见 `audit/platform-upgrade-0.10.4.1-20261230.md`。
- ✅ 第二套 0.10.3 环境全量迁移与 10 轮实测：技能 26/26、工作空间 20/20、文件 2566/2566、模型 9/9、Agent 1/1，见 `audit/platform-deploy-dev-b-next-20261223.md`；跨实例迁移能力见 `runbooks/instance-migration.md`。
- ✅ 0.10.4.1 版 Skillshub 私有库读回一致（`cb178999…`）、工作区副本 `synced/same`、ops-master Agent 包同步，见 `install-verification.md`。
- ✅ 历史证据：0.10.1.1 → 0.10.3（`audit/platform-upgrade-0.10.3-20261223.md`）；0.10.1.1 升级与 crt-policy 对齐（`audit/platform-upgrade-0.10.1.1-20261220.md`）；0.9.3 原生 Skillshub 上传/读回/发现/加载。
- ⚠️ 0.10.4.1 版 ops-master studio invoke 复测 **PENDING**：本机 qwen4 推理实例（18389/18390）停机导致 `INVOCATION_FAILED`（模型上游不可达，非 Skill 缺陷）；内容落地已由私有库/工作区/磁盘规范哈希确认，恢复后需按下方规程补验。

**真实调用复验规程（BLOCKED 解除条件，2026-12-15 立）**：

1. 恢复条件：模型上游端点可达（网络层 + 认证层均通过），由环境侧确认，非本仓可控。
2. 验证步骤：在授权环境完成一次端到端真实任务调用 → 记录请求/响应证据（脱敏）→ 更新本 README 与主站 Agent Registry 状态为 VERIFIED。
3. 红线：Skill 上传成功、结构校验成功 ≠ 真实任务成功；未取得第 2 步证据前，任何文档/页面不得表述为「已可调用」。
- ⚠️ 9090 为文档站，产品实例另有入口；仓库为独立技能仓库，不冒充产品源码仓库。
- ⚠️ 九个故障场景与真实评测指标均无授权环境 → `NOT_TESTED`；合成数据仅用于验证评分逻辑。

## 目录

```
SKILL.md（路由入口）/ manifest.yaml / VERSION / CHANGELOG.md
ENGINEERING_STANDARDS.md / CAPABILITY_MATRIX.md / CHANGELOG.md / install-verification.md
releases/docs/   历史发布说明与审计归档（RELEASE_NOTES / RELEASE-NOTES-V2.x / RELEASE-REPORT / RELEASE-AUDIT / RELEASE_PLAN_v2）
skills/      7 张模块路由卡
audit/       审计 + 容量升级审计 + v2 差距分析 + 0.10.0 / 0.10.1.1 / 0.10.3 / 0.10.4.1 升级与 dev-b-next 部署审计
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
