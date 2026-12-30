# Release Report · ai-agent-master v2.1.0

- 发布日期：2026-12-10
- 项目：`zhubao315/ai-agent-master`
- 旧版本：`skill-v2.0.0` / `2.0.0`
- 新版本：**`skill-v2.1.0` / `2.1.0`**
- 版本类型：MINOR
- 分支：`release/v2.1.0`
- 基线：remote `main` `fe7ded4` (`skill-v2.0.0`)
- Release：https://github.com/zhubao315/ai-agent-master/releases/tag/skill-v2.1.0
- Landing Page：https://zhubao315.github.io/ai-agent-master/
- Source：https://github.com/zhubao315/ai-agent-master

## 1. 发布概况

正式集成 `LLM Capacity Planner`：本地大模型部署容量评估、模型/硬件/推理引擎数据库、国产异构算力、兼容性硬门槛、容量与 KV Cache、并发、MoE、长上下文、量化、TP/PP/DP/EP、BOM/拓扑、测试生产、成本/TCO、Benchmark、数据治理、企业级生产验收。

不覆盖 remote v2.0.0 已有能力：Infrastructure Discovery、GPU & Capacity、ModelOps、AgentOps、AI Observability、SRE & Reliability、Agent Evaluation、21-check validation、schema、eval、installer、release governance。

## 2. 核心升级

### Added

- `scripts/llm_capacity/` + `scripts/llm_capacity_planner.py`
- `references/llm-capacity/`
- `runbooks/llm-capacity-assessment.md`
- `runbooks/llm-engine-selection.md`
- `runbooks/llm-production-acceptance.md`
- `runbooks/llm-benchmark-testing.md`
- `tests/capacity/`
- `tests/capacity-evaluation/round-01-functional/`
- `tests/capacity-evaluation/round-02-robustness/`
- `tests/capacity-evaluation/round-03-production/`
- `tests/capacity-evaluation/regression/`
- `tests/capacity-evaluation/red-team/`
- `RELEASE-AUDIT.md`
- `RELEASE-NOTES-V2.1.0.md`
- `docs/` GitHub Pages landing page
- `.github/workflows/pages.yml`
- `.npmignore` excludes Python cache artifacts from npm package

### Improved

- `SKILL.md` / `CAPABILITY_MATRIX.md` / README 路由与说明
- `CHANGELOG.md`
- `VERSION` / `manifest.yaml` / `package.json` / `dist/`
- `SHA256SUMS` / `dist/SHA256SUMS`
- `compatibility_matrix` v2.1.0
- `EngineSelector` / `AcceleratorSelector`
- `production_ready_candidate` vs `real_machine_verified` vs `production_ready`
- no-Benchmark warning

### Fixed during release testing

- Remote runbook section validation
- checksum regeneration order
- `compatibility_matrix` current version row
- `__version__` / output version sync to 2.1.0
- npm package cache artifacts exclusion
- GitHub Pages environment `github-pages` branch policy for `release/v2.1.0`

## 3. 测试情况

### Local full test

```text
npm test: PASS
remote validation: PASS=14 FAIL=0 BLOCKED=5 NOT_TESTED=2 NOT_APPLICABLE=0
tests/compatibility: PASS

Round 01 functional:      11 PASS
Round 02 robustness:       9 PASS
Round 03 production:       9 PASS
Long-term regression:     12 PASS
Core capacity tests:      42 PASS
Red Team:                 10 PASS
Capacity total:           93 PASS
```

- Round 01 report：`tests/capacity-evaluation/reports/ROUND-01-REPORT.md`
- Round 02 report：`tests/capacity-evaluation/reports/ROUND-02-REPORT.md`
- Round 03 report：`tests/capacity-evaluation/reports/ROUND-03-REPORT.md`
- Final acceptance：`tests/capacity-evaluation/reports/FINAL-ACCEPTANCE-REPORT.md`
- Red Team：`tests/capacity-evaluation/reports/RED-TEAM-REPORT.md`
- CI release branch + tag：GitHub Actions `skill validation (ai-agent-master v2)` success
- `sha256sum -c SHA256SUMS`：root + dist PASS
- `node bin/install.js --check-only`：PASS
- `node bin/install.js --dry-run`：PASS
- independent local tarball install + CLI：PASS
- independent GitHub `skill-v2.1.0` install + `validate-ecosystem`：PASS（57 accelerators / 23 engines / 24 compatibility）
- `npm pack` cache artifact check：PASS

### Preserved BLOCKED / NOT_TESTED

- ShellCheck not installed.
- Historical sensitive/topology scan needs manual review; no credential literal found.
- Plaintext http references need review.
- Skillshub API install/delete BLOCKED.
- `agent_invocation` BLOCKED.
- Real scenario acceptance NOT_TESTED.
- Windows runtime NOT_TESTED.
- ShellCheck not installed.
- Real Benchmark / BOM pricing / real machine verification NOT_TESTED.
- Real production ready NOT claimed.

## 4. 发布状态

| Item | Status | Evidence |
|---|---|---|
| Git commit | PASS | release branch commits |
| Push | PASS | `release/v2.1.0` |
| Tag | PASS | `skill-v2.1.0` annotated |
| Release | PASS | GitHub Release published |
| Pages | PASS | GitHub Pages deploy + online checks |
| Install | PASS | local tarball + GitHub tag |
| Uninstall | PASS | temporary installer test |
| Version consistency | PASS | VERSION/manifest/package/dist + tag |
| Checksums | PASS | root + dist |
| CI | PASS | release branch + tag |
| AI agent invocation | BLOCKED | no model upstream; not claimed |

## 5. 兼容性

| Version | Platform | Status |
|---|---|---|
| 2.1.0 | 0.9.3 | VERIFIED baseline preserved; no product-side change |
| 2.1.0 | other versions | PENDING |
| rollback | `skill-v2.0.0` | available |

## 6. 已知问题

- `agent_invocation` BLOCKED。
- `production_ready` 不可宣称；`production_ready_candidate` 不等于 `real_machine_verified`。
- Benchmark catalog 无真实数据；TTFT/TPOT/P95/P99/BOM/TCO 等待实测/询价。
- 国产硬件多数 confidence=D；兼容性 unknown/planned/experimental/unsupported 不得放行。
- `kunlunxin-native` 只是候选占位，不代表支持。
- 自动数据更新只有 governance + diff，未接 scheduled crawl + automatic PR。
- 无产品后端源码；无 RAG/向量库验证。
- Pages 已创建；主分支 `main` 已从旧 `skill-v2.0.0` **fast-forward** 到本 release；本 release 同时通过 `release/v2.1.0` + `skill-v2.1.0` tag 发布。

## 7. 下一阶段规划

1. 将 `release/v2.1.0` 通过 PR 合并到 `main`，启用 main Pages source 或保留 workflow branch policy。
2. 每周巡检：新模型、国产芯片、vLLM/SGLang/MindIE 版本、兼容性破坏性变化。
3. 每月更新模型/硬件/引擎/兼容矩阵；每季度生态成熟度复核；更新走 PR 审核。
4. 真实 Benchmark：TTFT/TPOT/P95/P99、KV/Preemption、throughput、GPU/NPU、power；校准理论估算。
5. 真实询价 + BOM/rack/power/cooling/TCO + 利用率。
6. 国产平台实机 PoC：Ascend 910C/950、Kunlunxin、Cambricon、Hygon、MetaX、Moore Threads。
7. BOM/拓扑自动生成、多模型 scheduler、fragmentation 仿真、完整 N+1 / DR 演练。
8. 完成 `agent_invocation` 与 Skillshub 发布后端到端复验。
