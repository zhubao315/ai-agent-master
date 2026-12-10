# ai-agent-master 本地大模型容量评估升级审计报告

> 证据状态：已验证（仓库 HEAD `7606897`、2026-12-10 只读审计）｜代码推导（现有文档/脚本的明确口径）｜待确认（平台实例当前版本与现场模型服务）｜不适用（未在现机启动推理负载做压测，R7）。
>
> 审计范围：`SKILL.md`、`README.md`、`manifest.yaml`、`VERSION`、`CHANGELOG.md`、`package.json`、`references/`、`runbooks/`、`scripts/`、`tests/`、`deploy/`、`bin/`、`dist/`、`.github/workflows/`。
>
> 审计纪律：全程只读，未修改基线文件；新增 `scripts/llm_capacity/` 为本次升级工作区内容，不计入基线。

## 1. 基线结论

- 仓库为单提交发布基线 `7606897`（`release: ai-agent-master v1.0.0`），版本链一致：`VERSION=1.0.0`、`manifest.skill_version=1.0.0`、`package.json.version=1.0.0`、`README` badge `v1.0.0`。
- `dist/` 与根目录 `SKILL.md`、`manifest.yaml`、`VERSION` 逐字节一致；`dist/SHA256SUMS` 三条摘要校验通过。
- `npm test` 基线通过：`validate-skill: OK`、`structure: PASS`。
- 现有测试只有 2 个可执行脚本（structure / compatibility），无 pytest 发现机制；`tests/scenarios/cases.md`、`tests/safety/cases.md` 为人工表格且多为「待执行」。
- `package.json.files` 已包含 `scripts/`、`tests/`、`references/`、`runbooks/`、`audit/`，新增这些目录下的文件无需改发布白名单。
- CI（`.github/workflows/test.yml`）运行 validate → structure → `npm install . --ignore-scripts`，但不运行容量测试，也不校验 `dist/SHA256SUMS`。

## 2. 已有能力（可复用）

| 能力 | 位置 | 可复用内容 |
|---|---|---|
| 容量方法论 | `references/resource-assessment.md:1-54` | 组件配额、并发四层折算、`λ=U×r/60`、`C=λ×W`、`Q=λ×p×m×(1+ρ)`、`N=max(N_thr,N_con)`、扩容阈值、长上下文 TTFT 锚点 |
| GPU 诊断 | `references/gpu-management.md`、`runbooks/gpu-diagnosis.md` | `nvidia-smi` 只读采集、GPU 归属拓扑、R7「不得新起推理负载」 |
| 性能纪律 | `references/performance-optimization.md`、`runbooks/performance-tuning.md` | 容量不只由 GPU 决定、阶梯并发、P95/P99 门槛、无法置信时不得输出臆测数字 |
| 模型接入 | `references/model-management.md`、`runbooks/model-deploy.md` | 模型目录字段、Base URL/模型名/图片输入/`json_object`/`json_schema` 检查项 |
| 证据四分法 | `SKILL.md:25`、各 `references/*.md` 首行 | 已验证 / 代码推导 / 待确认 / 不适用；「待确认」不得作为操作依据 |
| runbook 模板 | 10 个 `runbooks/*.md` | 统一的 12 节结构，可直接套用容量评估 runbook |
| 只读采集 | `scripts/collect-resources/collect.py` 等 | stdlib-only、JSON stdout、无凭据落盘 |
| 版本/发布链 | `VERSION`/`manifest`/`dist`/CI | 单点联动，改动时需同步重算摘要 |

## 3. 缺失能力与需求差距

1. 没有独立模型结构数据库：现有文档只记录模型名、Base URL、上下文，缺少层数、KV Heads、Head Dim、参数量、MoE 专家数、量化权重大小。
2. 没有加速器数据库：只记录本机 7×4090 基线，缺少 H200/B200/昇腾/国产 NPU 的可比较规格与置信度字段。
3. 没有可执行容量计算：现有公式散落在 Markdown，不能输入参数后复算，也没有单元测试。
4. 没有推理框架兼容矩阵：vLLM/CANN/ROCm 等只在文本中提到「待确认」，无法按硬件 + 框架 + 模型 + 量化判断可行性。
5. 没有 Benchmark 校准层：无法区分理论估算、公开实测、实机验证；厂商峰值算力不能直接换算 Token/s。
6. 没有多平台方案比较、BOM、网络拓扑、投资估算与反向容量评估。
7. 场景测试 `tests/scenarios/cases.md:5-7,11` 均为「待执行」，尚未成为可执行验收。

## 4. 需要修正的技术问题

| # | 问题 | 证据 | 处置 |
|---|---|---|---|
| T1 | README 写「8 份审计报告」，实际 `audit/` 为 7 份 | `README.md:33` vs `CHANGELOG.md:5` | 改为 7；本次审计新增第 8 份后同步改为 8 |
| T2 | `manifest.source.commit` 指向文档站仓库提交，易被误读为技能仓库提交 | `manifest.yaml:17-20` vs `git rev-parse HEAD` | 明确为文档站来源，或改为技能仓库 HEAD 并添加 scope 说明 |
| T3 | 新模块 `__version__=1.1.0` 与基线 `1.0.0` 不一致 | 工作区 `scripts/llm_capacity/__init__.py:8` | 随版本升级统一为 1.1.0 |
| T4 | 新包导入依赖文件未同时存在会导致包不可用 | 工作区 `__init__.py` 导入顺序 | 保持所有模块同时落地并测试导入 |
| T5 | `kv_cache.py` 中 `measured:` 字符串先 `int()` 再判断，警告分支不可达 | 工作区旧版 `kv_cache.py:137,159` | 先在字符串分支剥离前缀再转 int（已修） |
| T6 | `model_memory.py` 在覆盖权重字节时仍强制要求 `total_parameters` | 工作区旧版 `model_memory.py:87-99` | 仅参数公式分支校验（已修） |
| T7 | GPU 采集脚本 4 字段 vs runbook 3 字段，且 CSV 值带单位 | `collect-resources/collect.py:10` vs `gpu-management.md:27` | 新模块不直接消费该字符串；如需消费先归一化 |
| T8 | 采集脚本错误语义不一致（`unavailable:` vs 空串） | `collect-resources` vs `check-dependencies` | 新模块统一抛错/返回 None，不沿用 `shell=True` 拼接 |
| T9 | `tests/compatibility/test_compatibility.py` INFO-only、无断言 | `test_compatibility.py:13-14` | 不作为门禁；新增容量测试必须真实断言 |
| T10 | `dist/SHA256SUMS` 仅覆盖 3 文件且 CI 不校验 | `dist/SHA256SUMS`、CI 步骤 | 每次改 `SKILL.md`/`manifest`/`VERSION` 后同步重算并 `sha256sum -c` |
| T11 | 未声明 Python 版本；新模块使用 `int | None` 注解 | `package.json`、新模块文件头 | CI 当前 Python 3.11 兼容；文档注明 Python ≥3.10 |
| T12 | deploy 脚本硬编码技能名 | `deploy/*.sh` | 本次仍为单技能，不拆独立 skill，保持兼容 |
| T13 | 新 Python 包用下划线命名，与现有连字符脚本目录不同 | `scripts/` 目录 | 保持 `llm_capacity` 便于 import；CLI 薄封装为 `scripts/llm_capacity_planner.py` |
| T14 | 基线时效：2026-11-24 快照，License 到期 2026-11-28 | `environment-baseline.md:32-33` | 不把旧基线当当前事实；容量计算只使用用户/官方输入，现场数据需重新采集 |

## 5. 兼容性风险

- R7：多卡显存高占用（部分 >47 GiB），不得在现机启动推理负载压测。新引擎必须保持纯离线计算。
- manifest `validation.agent_invocation: BLOCKED`（模型上游 `:18087` 不可达）：不得宣称新增能力已被 AI 端到端调用验证。
- 默认模型链路冲突（`:18087` 已停 vs `/api/health` 仍返回旧值）为「待确认」，不得作为容量输入依据。
- 平台仅验证 0.9.3；通用容量结论属于跨版本推断，需标注。
- `/data` 已用 80%，新增数据库/基准文件应保持小体积，避免无引用的大文件。

## 6. 推荐实施顺序

1. 稳定计算内核并完成 20+ 单元测试（P0）。
2. 建立最小模型/硬件/框架数据目录，所有记录带来源、日期、置信度、状态（P0）。
3. 新增 `references/llm-capacity/` 设计/公式/数据说明与 `runbooks/llm-capacity-assessment.md`（P0）。
4. 最小改动 `SKILL.md` 路由，仅新增必要引用，遵守一次最多加载 2–3 份参考。
5. 更新结构测试清单、CI 与 `npm test`，把所有新增测试纳入门禁。
6. 统一 VERSION/manifest/package/README/CHANGELOG，再同步 `dist/` 与 `SHA256SUMS`。
7. 保留 `agent_invocation: BLOCKED`，不修改安装验证结论；现场安装/读回需在恢复模型上游后另做。

## 7. 审计边界声明

- 本报告未读取产品后端源码（仓库为 documentation-only）。
- 未对任何 GPU/推理服务执行写操作或压测。
- 未把用户提供的硬件宣传数值当作已核实数据；数值真实性和来源由后续数据文件逐条标注。
