# ModelOps 标准操作流程

> 证据：`references/modelops.md`、`references/model-management.md`、`references/inference-operations.md`、`references/gpu-capacity-engineering.md`。模型配置为变更：审批 + 备份 + dry-run + 测试环境验证。生产默认只读。

## 1 适用版本

- Product 0.10.0 / 0.10.0.3（见 `manifest.yaml#compatibility`）；模型目录 `/pages/models-admin`、`GET /api/admin/models`；本地网关统一入口由现场配置注入。
- 推理框架类型与启动参数未取得证据 → PENDING，不作源码级断言。

## 2 操作环境

- 主引擎容器 + 本地模型网关；模型配置在平台侧，推理服务在网关/后端侧，二者分开验证。
- 默认模型上游存活状态 PENDING（审计与随包文档冲突）；变更前必须以 `/api/health` + 模型管理页实测为准。

## 3 风险等级

- **MEDIUM**：平台模型目录配置（可回退，影响全部会话）。
- **HIGH**：路由全量替换、量化/权重切换、推理服务重启、PUBLIC 路由暴露面变化。
- **禁止**：在此机新增推理负载做测试（R7）；无审批的生产切换。

## 4 前置条件

- 审批单、维护窗口、旧配置快照（modelId/baseUrl/默认模型/量化）、日常备份。
- 测试环境已验证新模型真实调用与回滚路径；Key 只从环境变量注入，不回显。
- 容量估算已完成（`scripts/capacity/estimate.py`），含假设与置信度。

## 5 需要检查的信息

- `/api/health` 的 `model` 字段、`GET /api/admin/models` 目录、网关 `GET /v1/models` 五个统一名。
- 后端 `/health`、`/v1/status`、槽位、显存（`nvidia-smi`）；`ready_targets` 不作健康依据。
- 证据冲突处理记录（`:18087` 上游存活）。

## 6 具体操作

1. 只读体检：三探针 + 网关模型列表 + 后端状态；先统计再样本。
2. 容量校验：用参数量/量化/上下文/并发跑估算器；不足则不进入变更。
3. 目录变更：在模型管理页填写 baseUrl/model/上下文，保留旧条目；保存后立即真实调用一条消息。
4. 路由变更：`add-targets` 全量传入；改访问策略走 `POST .../access`；先测试环境验证。
5. 量化/权重切换：逐模型灰度，记录旧权重与启动参数；禁止一次性全量替换。
6. 基准：按 `references/modelops.md` §7 场景采集 TTFT/TPOT/吞吐/错误率，与估算对照。

## 7 实际命令

```bash
curl -kfsS <产品端点>/api/health
curl -s http://127.0.0.1:808/healthz
curl -s -H "Authorization: Bearer $KEY" http://127.0.0.1:808/v1/models
nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader
python3 scripts/capacity/estimate.py --params-b <B> --bits <8|16|4> --context <N> --concurrency <N>
# 平台侧 GUI 操作精确路径待确认，需在测试环境验证后补充；不得照抄占位符上生产
```

## 8 预期结果

- 网关模型列表含目标名；对话/生图返回正常；不存在模型返回 404。
- 平台真实发消息有输出、历史可重读；旧条目仍可用；无 Key 出现在日志/文档。

## 9 验收标准

- [ ] 审批、备份、dry-run、旧配置快照齐全。
- [ ] 真实调用 + 基准对比通过；证据冲突项已确认并记录。
- [ ] 事件加固单元未受影响；容量结论标注假设与置信度。

## 10 失败处理

| 现象 | 处置 |
|---|---|
| 全部会话失败且指向已停止上游 | 先实测确认，再按备份切换；测试环境验证后方可生产 |
| 网关 503 / 模型名缺失 | 查后端与路由 target；必要时用已记录直连备选（需审批） |
| 生图 `/edits` 用错接口 | 仅 H3 支持 edits；其余用 generations |
| 容量不足（N_max<并发） | 缩上下文/改量化/加实例，重新估算；不得硬上 |
| Key 401 | 仅从受控 env 注入，不回显；确认路由 authed/public 状态 |

## 11 回滚步骤

- 平台配置回退：恢复旧 modelId/baseUrl/默认模型（配置回退，非数据库迁移）。
- 推理服务：用已记录旧权重/镜像/启动参数逐项切回；不得在本机新增测试负载。
- 路由：按备份的 target 列表全量恢复；验证 PUBLIC/AUTHED 策略。

## 12 操作记录

| 时间 | 变更项 | 审批人 | 旧配置快照 | 容量估算 | 真实调用/基准 | 回滚点 | 遗留项 |
|---|---|---|---|---|---|---|---|
| | | | | | | | |
