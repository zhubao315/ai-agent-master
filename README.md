# ai-agent-master

<p align="center">
  <img alt="Skill" src="https://img.shields.io/badge/skill-ai--agent--master%200.10.4.1-7c3aed?style=flat-square">
  <img alt="Platform" src="https://img.shields.io/badge/platform-AI--Agent%200.10.4.1-2563eb?style=flat-square">
  <img alt="License" src="https://img.shields.io/badge/license-Apache--2.0-6b7280?style=flat-square">
  <a href="https://github.com/zhubao315/ai-agent-master/releases/tag/skill-v0.10.4.1"><img alt="Release" src="https://img.shields.io/badge/release-skill--v0.10.4.1-2ea44f?style=flat-square"></a>
</p>

> AI-Agent 平台全生命周期工程与运维技能：环境发现、容量与模型规划、部署与升级、安全加固、迁移、故障诊断与交付报告。以真实运行环境为事实源，证据优先、生产默认只读、不编造。

**📘 完整文档站（GitHub Pages）**：<https://zhubao315.github.io/ai-agent-master/>（由 `zhubao315/ai-agent` 构建；扩展包权威文档见 [python-pptx](https://zhubao315.github.io/ai-agent-master/deploy-ops/config/sandbox/python-pptx/) 与 [custom-packages](https://zhubao315.github.io/ai-agent-master/deploy-ops/config/sandbox/custom-packages/)）

## 快速开始

```bash
npm install -g github:zhubao315/ai-agent-master#skill-v0.10.4.1
ai-agent-master                      # 安装/升级到 ~/.config/opencode/skills
ai-agent-master --check-only         # 只校验
ai-agent-master --dry-run            # 预演目标，不写入
ai-agent-master --uninstall          # 卸载
```

免安装：`npx github:zhubao315/ai-agent-master#skill-v0.10.4.1`

**版本策略**：自 0.10.3 起技能与 Agent 平台**同号**（`manifest.yaml#version_policy: follow-agent-version`），随平台发版发布 `skill-v<版本>`。历史标签 `skill-v1.0.0` ～ `skill-v0.10.3` 保留，资产归档于 `releases/docs/` 与 `releases/`。发布说明见 [CHANGELOG.md](CHANGELOG.md) · [GitHub Release](https://github.com/zhubao315/ai-agent-master/releases/tag/skill-v0.10.4.1)。

## 兼容基线

| 技能 / 平台 | 状态 | 核心依据 |
|---|---|---|
| **0.10.4.1**（0.10.4 / 0.10.4.1） | `VERIFIED` | DB 026 · ONLYOFFICE 10.0.0 + 强制 HS256 JWT · Deploy 0.6.28 / Image 0.5.65 · `verify` **22/22**，见 `audit/platform-upgrade-0.10.4.1-20261230.md` |
| 0.10.3 | VERIFIED（历史） | `audit/platform-upgrade-0.10.3-20261223.md`（r17/r19 并存，20/20） |
| 2.x / 1.x | VERIFIED / DOCUMENTED（历史） | 0.10.0～0.10.1.1 / 0.9.3，见 `install-verification.md` |
| 其它 | `PENDING` | 禁止高风险操作 |

> 运行前核对 `manifest.yaml#compatibility` 与现场 `installed-state.json#productVersion`；0.10.x 要求宿主内核 **≥ 5.6**（openat2），4.19 系请留在 ≤0.9.3。

## 能力模块

| 模块 | 路由卡 | 代表产物 |
|---|---|---|
| Infrastructure Discovery | `skills/infrastructure-discovery.md` | `scripts/discovery/discover.py`、`scripts/check-dependencies/check.py` |
| GPU & Capacity / LLM Capacity Planner | `skills/gpu-capacity.md` | `scripts/llm_capacity_planner.py`、`references/llm-capacity/DESIGN-V2.md` |
| ModelOps | `skills/modelops.md` | `runbooks/modelops.md` |
| AgentOps | `skills/agentops.md` | `runbooks/agentops.md` |
| AI Observability | `skills/ai-observability.md` | `scripts/observability/probe.py` |
| SRE & Reliability | `skills/sre-reliability.md` | `runbooks/postmortem.md` |
| Agent Evaluation | `skills/agent-evaluation.md` | `evals/runner.py`、`evals/cases.json` |
| Sandbox Extension Packages | `skills/sandbox-packages.md` | `runbooks/sandbox-packages.md` |

**重点 Runbook**：`runbooks/office-jwt-hardening.md`（0.10.4 安全部署）· `runbooks/instance-migration.md`（跨实例按单元迁移）· `runbooks/upgrade.md` / `runbooks/rollback.md` / `runbooks/fault-scenarios.md`。工程规范见 `ENGINEERING_STANDARDS.md`，模块矩阵见 `CAPABILITY_MATRIX.md`。

## 实测验证

- ✅ **0.10.3 → 0.10.4 → 0.10.4.1 安全大版本**：旧 9.4.0 卷干净重建、强制 HS256 JWT、8443 白名单、`ai-agent-office-net` 隔离；`verify` **22/22**、DB 026、AllFonts 基线不变、cli.json 0.2.57。
- ✅ **跨实例全量迁移与 10 轮实测**（8060→8065）：技能 26/26、工作空间 20/20、文件 2566/2566、模型 9/9、Agent 1/1。
- ✅ **发布同步**：私有库 / 工作区规范哈希 `cb178999…` 一致；ops-master Agent 包同步 87581B。
- ⚠️ **studio invoke 复测 PENDING**：本机 qwen4 推理实例停机导致模型上游不可达（非 Skill 缺陷）；内容落地已四方哈希确认，上游恢复后按复验规程补测。

## 目录

```text
SKILL.md / manifest.yaml / VERSION / CHANGELOG.md / install-verification.md
skills/      7 张模块路由卡        runbooks/    21 份 12 节标准操作流程
audit/       升级与部署实测审计     references/  专业参考 + llm-capacity/
scripts/     采集器与统一验证框架   tests/       单测 / 故障场景 / 容量评测
releases/    发布资产 + docs/ 历史发布说明归档   dist/  发布副本 + SHA256SUMS
```

## 本地校验

```bash
python3 scripts/validate-skill/validate.py          # 21 项检查，当前 14 PASS / 0 FAIL
python3 tests/compatibility/test_compatibility.py   # 静态兼容性矩阵
npm test                                             # 全量单测
```
