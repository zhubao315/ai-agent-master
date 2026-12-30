# Release Audit · ai-agent-master v2.1.0

- 审计日期：2026-12-10
- 基线远端：`origin? none configured locally; upstream/main` = `fe7ded4` (`skill-v2.0.0`)
- 目标版本：**2.1.0**
- 目标 Tag：`skill-v2.1.0`
- 发布类型：MINOR

## 1. 仓库状态

### 发现

- 本地工作区原本基于 `skill-v1.0.0` + 本地 V1.3.0 修改，未配置 remote。
- 当前已保留原工作区 `/oc/skill-repos/ai-agent-master` 与备份 `/tmp/opencode/ai-agent-master-local-backup`。
- 远端 `main` 已有 `skill-v2.0.0`；远端已存在 `skill-v1.1.0`；`skill-v1.0.0`；不能发布 `1.3.0` 覆盖 `2.0.0`。
- 远端 `skill-v2.1.0` 在本地抓取后未显示；发布前仍需重新 `ls-remote` 确认不存在。
- 远端 v2.0.0 已有 `scripts/capacity/estimate.py`，本次不覆盖，新增 `scripts/llm_capacity_planner.py` + `scripts/llm_capacity/`。
- 远端 v2.0.0 有 21-check validation；本次保留并追加 Capacity tests / CI gates。
- 目标分支：新 worktree `/tmp/opencode/ai-agent-master-release` based on `upstream/main`，detached HEAD；发布前创建 `release/v2.1.0` 或从 `main` 建 PR 由 maintainer 审核。

### 已保留

- 原有 Infrastructure Discovery / GPU Capacity / ModelOps / AgentOps / Observability / SRE / Evaluation。
- 原有 installer、deploy、uninstall、verify、schema、eval、releases。
- 原有 checksums 与历史 tags，不改写 `skill-v1.0.0` / `skill-v1.1.0` / `skill-v2.0.0`。

## 2. 版本一致性

| 位置 | 目标值 |
|---|---|
| `VERSION` | `2.1.0` |
| `manifest.yaml#skill_version` | `2.1.0` |
| `package.json#version` | `2.1.0` |
| `dist/VERSION` | `2.1.0` |
| `dist/manifest.yaml#skill_version` | `2.1.0` |
| `dist/SKILL.md` | root `SKILL.md` 同步 |
| `package-lock.json` | `2.1.0`（npm lock regeneration） |
| `README.md` badge/install | `v2.1.0` / `skill-v2.1.0` |

## 3. 三轮 + Red Team + Regression

来源报告：

- `tests/capacity-evaluation/reports/ROUND-01-REPORT.md`
- `tests/capacity-evaluation/reports/ROUND-02-REPORT.md`
- `tests/capacity-evaluation/reports/ROUND-03-REPORT.md`
- `tests/capacity-evaluation/reports/FINAL-ACCEPTANCE-REPORT.md`
- `tests/capacity-evaluation/reports/ROUND-03-REPORT.md` + `FINAL-ACCEPTANCE-REPORT.md`
- `tests/capacity-evaluation/red-team/test_red_team.py`

### Capacity test counts（实际运行）

```text
tests/capacity:                         42
Round 01 functional:                    11
Round 02 robustness:                     9
Round 03 production:                     9
Long-term regression:                   12
Red Team:                               10
Capacity total:                         93
```

Capacity test counts exclude remote v2.0.0 own validation/eval/scenario tests; full `npm test` output will record those separately.

## 4. 本次发现与修复

1. 远端已发布 v2.0.0，本地 v1.3.0 不能当 minor release；改为 v2.1.0 incremental。
2. `runbooks/llm-benchmark-testing.md` 未满足 remote 12-section validator；已重排并补 `需要检查的信息` + `实际命令`。
3. Red Team `test_03` 发现 no-Benchmark warning 话术不明确；新增厂商峰值不能直接换算 Token/s + 必须实测 Benchmark warning。
4. `kunlunxin-native` 引擎占位已加入，但兼容状态仍 `unknown`，不视为支持。
5. `production_ready` 与 `real_machine_verified` 分离；不把 `production_ready_candidate` 写成 ready。
6. `check_data_governance` `source_url` vs `evidence_url` 分流检查。

## 5. 外部阻断

- `gh` CLI 未安装。
- 本地 remote 未配置；远端可读，但**push 写权限未验证**。
- `GITHUB_TOKEN` / `GH_TOKEN` / `GITHUB_AUTH_TOKEN` 是否存在只做存在性检查，不输出值。
- Skillshub API credentials 不可用。
- GitHub Pages 部署状态不可检查。
- ShellCheck 不安装；保留 BLOCKED，不改写 PASS。
- 真实 `agent_invocation` BLOCKED；不做真实生产调用。
- Windows runtime NOT_TESTED。
- Real Benchmark / BOM price / real_machine_verified / production ready NOT_TESTED / UNKNOWN。
- 无产品后端源码；无生产变更。
- 远端 `main` 已前进；不强制覆盖。

## 6. 验证状态

- Baseline remote v2.0.0 full `npm test`: `FAIL=0`; BLOCKED/NOT_TESTED preserved.
- Current v2.1.0: see `tests/VALIDATION_REPORT.md` and generated release validation output.
- Link checker: all local refs checked.
- Installer `--check-only` + `--dry-run`: check output.
- SHA256 root + dist checksums: regenerate after `git add`.
- npm lock version: regenerate.

## 7. 发布条件

若全量测试 `FAIL=0`、checksums PASS、links PASS、version PASS、无新增阻断性缺陷、远端 tag/release 不存在、push/Pages 权限可用，则可发布。

否则输出 `RELEASE-REPORT.md` 与剩余清单，不伪造 GitHub Release、Pages、real-world production ready。
