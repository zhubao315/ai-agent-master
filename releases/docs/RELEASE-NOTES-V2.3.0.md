# AI Agent Master v2.3.0 — 内核版本门槛（openat2 ≥ 5.6）

- 发布日期：2026-12-18
- 版本类型：MINOR（安装/升级内核门禁增量；不新增产品能力声明）
- Tag 目标：`skill-v2.3.0`
- 兼容状态：skill 2.3.0 × platform 0.10.0 / 0.10.0.3 → `DOCUMENTED`（兼容基线同 2.2.1×0.10.0=VERIFIED；内核判定逻辑已单测，Skillshub 重传与运行时复测 PENDING）

## 为什么发布

2026-12-18 离线环境（web-0001，内核 `4.19.0-arm64-server`，ARM64）升级 Product 0.10.0.3 后「资源-工作文件」面板全部失效：0.10.x 双引擎 Sandbox 文件通道（`system-workspace-files` / `system-project-files` 常驻容器内 `sandbox-execd`）以 Linux **openat2(2)** 受限读写 `/workspaces`、`/projects`（厂商 0.10.0 文档 `runtime-layout` 原文），openat2 需内核 ≥5.6；4.19 系内核返回 ENOSYS，被后端包成「请求参数或配置不正确」通用 400 文案且不记 4xx 日志。技能原有安装前置检查（架构/端口/Docker API/Node）**拦不住该故障模式**——操作者会在安装完成后才暴露问题。≤0.9.x 无此依赖。

## 主要变更

- **内核机械判定**：`scripts/check-dependencies/check.py` 解析 `uname -r` 对照目标产品版本（installed-state / `AI_AGENT_TARGET_PRODUCT_VERSION` / 缺省 0.10.0，fail-closed）——0.10.x 要求 ≥5.6，低于即 `kernel.level=fail` 且退出码 1；≤0.9.x 仅 warn；不可解析 PENDING。
- **发现联动**：`scripts/discovery/discover.py` 在 kernel <5.6 时记 gap（不改变输出 schema）。
- **Runbook 前置**：`runbooks/deploy.md` §4 前置条件与 §5 检查清单加入内核项与 `uname -r`、check.py 门禁。
- **排障条目**：`references/troubleshooting.md` §7（症状/根因/验证/处置/现场证据；含与「升级残留旧版记录字段 400」这一独立故障模式的区分）。
- **基线登记**：`references/environment-baseline.md` 内核要求行。
- **矩阵与账本**：`manifest.yaml` 兼容矩阵新增 2.3.0 × 0.10.0（DOCUMENTED），补录缺失的 2.2.1 × 0.10.0（VERIFIED）行并修复既有 compatibility 测试 FAIL；证据账本新增 EV-20261218-01。
- **五处同步**：VERSION / manifest.yaml / package.json / CHANGELOG / dist。

## 验证

- 内核判定单测：`4.19.0-arm64-server` × 0.10.x → fail；× 0.9.x → warn；`5.10.134-*`、`7.0.0-48-generic` → ok；不可解析 → PENDING；目标版本缺省 → 按 0.10.0 判（fail-closed）。
- `check.py` 本机实测：kernel 7.0.0-48-generic → `level=ok`、退出码 0、JSON 原有键不变。
- `discover.py` 冒烟：本机无新增 gap。
- 完整结果以本次提交触发的 CI（`.github/workflows/test.yml` 18 步）为准。

## 联动更新（非本仓库）

- 文档站 `ai-agent-site` 11 页同步内核 ≥5.6 要求与推荐发行版清单（deploy/main §1.2 权威块、xinchuang 专节、vm/tools/prepare/single-instance/install-troubleshooting/config-upgrade/arm64-offline/tencentos4/PRD NFR-B3）。
- 离线环境排查工具包 `/tmp/opencode/offline-diag-kit/`（README 根因 A/B 分诊）。
