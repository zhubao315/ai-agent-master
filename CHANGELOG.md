# Changelog

## 1.1.0 (2026-12-07)

- 新增 `ENGINEERING_STANDARDS.md`：六态证据账本、FDE 上下文、Runbook Schema、风险分类、人工审批、兼容性矩阵、验证框架、发布治理。
- 新增 `CAPABILITY_MATRIX.md` 与 Observability、Reliability Engineering、Agent Evaluation、Lifecycle Governance 四个模块参考。
- 统一验证框架 `scripts/validate-skill/validate.py`：14 项检查，结果区分 PASS/FAIL/BLOCKED/NOT_TESTED/NOT_APPLICABLE；替换兼容性空断言。
- 安全加固：默认校验 TLS、凭据不进入 argv、脚本不用 `shell=True`、安装器路径护栏与 `--dry-run`。
- 新增 `releases/v1.0.0/` 归档（取自 tag `skill-v1.0.0`），历史发布资产不改写。
- CI 扩展为验证框架 + 兼容性 + 结构 + ShellCheck + SHA256 + 安装器检查。
- 已知限制保持不变：`agent_invocation` 仍为 BLOCKED；RAG/向量库不适用；无产品源码仓库。

## 1.0.0 (2026-11-24)

- 基于真实环境完成 Phase 1 审计（`audit/` 7 份报告），明确 9090 为文档站、产品实例为 38060/8060、产品源码仓库缺失等受阻项。
- 实测原生 Skillshub 上传/读取/删除往返，确认平台支持标准 SKILL.md frontmatter 格式。
- 建立技能骨架、manifest、原生安装/卸载/验证脚本与结构校验脚本。
- 参考文档与 runbook 仅依据已验证证据编写，未验证项标注「待确认」。
