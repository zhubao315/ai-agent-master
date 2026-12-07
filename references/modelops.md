# ModelOps（模型工程化运维）

> **证据状态**：`CODE_DERIVED`（模型目录、网关路由、后端端口来自随包文档与审计）｜`PENDING`（默认模型上游存活、推理框架类型/启动参数、现场 Key 与路由最新状态）｜`NOT_APPLICABLE`（源码级推理链路审计）。
> 生产默认只读；模型变更为 MEDIUM~HIGH，须审批 + 备份 + 测试环境验证。

## 1 部署与加载

- 平台入口：管理员「模型管理」`/pages/models-admin`；`GET /api/admin/models` 核对目录与 `defaultModel`（CODE_DERIVED）。
- `modelId` 全局唯一、不含大写；保存会写完整配置，无"留空不修改"；workspace/Studio/Invocation 只引用 `modelId`。
- 本地网关统一名（随包文档 2026-11-11）：`qwen3.8-flash-next`、`minimax-h3-image`、`qwen-image-2.1`、`moss-image`、`laya`；对话 `/v1/chat/completions`，生图 `/v1/images/generations`（H3 另支持 `/edits`）。
- **证据冲突**：审计记录默认 `glm-5.3-flash-local` → `<内部模型端点>`，文档记该上游 2026-11-05 停止；当前生效链路 PENDING，变更前用 `/api/health` 与模型管理页"测试模型"实测。

## 2 量化

- 量化位宽决定权重显存（`bits/8`），但精度/TTFT/吞吐影响必须实测，不得按名字推断（见 `gpu-capacity-engineering.md`）。
- INT8 KV Cache 需引擎支持；量化元数据开销默认按 8% 估算（ASSUMED）。
- 换量化权重属 HIGH 变更：保留旧权重目录与镜像/启动参数，逐模型灰度，记录基准对比。

## 3 推理引擎配置

- 推理框架具体类型（vLLM / SGLang / 其他）与并发槽位、KV Cache 策略、量化参数：**PENDING**（无源码、未读推理容器启动参数）。
- 已知量级锚点：集群 `least_conn` 自动切换、槽位数、网关 80/20 加权路由（随包文档，CODE_DERIVED）。
- 禁止凭网关名推断引擎类型或修改未验证参数。

## 4 健康检查

```bash
curl -s http://127.0.0.1:808/healthz                      # ok（网关）
curl -s -H "Authorization: Bearer $KEY" http://127.0.0.1:808/v1/models
curl -kfsS <产品端点>/api/health                            # 实例默认模型
```
- 判定：模型列表含目标名、单请求 200 且 `choices` 正常、不存在模型返回 404 而非静默回落。
- `ready_targets` **不是健康依据**（不随上游存活变化）。

## 5 路由与故障切换

- `POST /v2/model-routes/{id}/add-targets` 为**全量替换**，须一次传全部 target（建议用 Web UI）；`PUT /v2/model-routes/{id}` 不接受 `access_policy`，改策略走 `POST .../access`。
- 直连备选：对话 `:18086`/`:18103`；生图 shim；决策 `:8900`；OXR `:18094`（非 OpenAI 协议，不挂路由）。
- 4 条 PUBLIC 路由不校验 Key → 暴露面取决于 Caddy/防火墙；改路由须审批并验证回退。

## 6 版本管理

- 记录：modelId、provider、model、baseUrl、量化、上下文、Thinking Profile、Token 归属、变更单号、旧配置快照。
- 保留旧条目为备用而非删除；确认无 workspace/脚本/外部调用仍引用旧 `modelId`。

## 7 性能基准

- 场景：单用户基线、阶梯并发、稳态 30 分钟、长上下文、故障注入；每级稳定 ≥5 分钟。
- 指标：TTFT P95、TPOT、吞吐、错误率、显存水位；与 `references/gpu-capacity-engineering.md` 的估算对照。
- 吞吐随同机负载波动 ±30%，只作量级比较，不是 SLA；不得在现机新增测试负载（R7）。

## 8 禁止项

- 不输出 API Key/Token；不在文档写真实 Key 路径之外的凭据信息。
- 不把"模型列表可见"写成"平台实际调用成功"（发现 ≠ 调用）。
