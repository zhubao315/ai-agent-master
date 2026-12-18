# 故障排查索引

> **证据状态**：已验证（现场服务清单、风险登记册、健康接口实测）｜代码推导（随包文档 `ops/troubleshooting`、模型网关排障表、`architecture/system` 错误码）｜待确认（现场具体告警/日志、默认模型上游存活）｜不适用（RAG/向量库类故障——现网无此服务）。
>
> 生产只读；先汇总后样本。重启/切换/迁移需审批，先看 `runbooks/incident-response.md`。

## 1. 定位顺序（已验证的环境事实）

1. 目标搞错？9090 是文档站，产品是 38060/8060（风险 R1）。
2. 五容器状态：`docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'`。
3. 健康检查：`curl -kfsS https://<ip>:8060/api/health`（实测 200）。
4. 双引擎：`systemctl is-active docker-sandbox containerd-sandbox ai-agent-sandbox-proxy docker`。
5. 资源：`nvidia-smi`、`df -h /data /`、`free -h`（`/data` 已 80%）。
6. 事件加固：`systemctl is-active ai-agent-incident-containment-20261115.service`（勿停用）。

## 2. 容器 / 端口类（代码推导，随包文档）

- 容器起不来：`docker logs ai-agent-<实例>-server`；`ss -tlnp | grep -E ':(8060|8061|8062|8063)'`；`df -h /data/ai-agent`。
- 端口冲突：改 `deployment.env` 中 `AI_AGENT_PUBLIC_PORT` / `ONLYOFFICE_PUBLIC_PORT` / `QUSE_PUBLIC_PORT` / `BROWSER_PREVIEW_PUBLIC_PORT`，改后重新 apply；五端口必须互不相同。
- 权限：`chmod -R 755 /data/ai-agent/`、`chown -R root:root /data/ai-agent/`（变更需审批）。
- SSL/ACME：查域名解析与 80/443 出网；自定义证书放 `/data/ai-agent/generated/caddy/`；证书续期 `site-certs-renew.service`。
- 安装报 `target Image is unavailable after archive load`：经典 overlay2 与 containerd 的 IMAGE ID 不同，属镜像存储后端问题（见 FAQ 部署篇）。

## 3. 模型 / 推理类（代码推导，随包文档）

| 现象 | 排查 |
|---|---|
| 对话全失败 | 默认 `glm-5.3-flash-local` 指 `:18087` 可能已停（**待确认**）；改指 `:808`/`:18086`，见 `model-management.md` |
| 网关 401 | Key 错误或路由是 authed；public 路由不会 401 |
| 有 key 仍 403 | authed 路由上 key 的 `allowed_model_names` 不含该模型 |
| 别的模型的 key 也能用 | 该路由 public，`allowed_model_names` 不生效 |
| 路由 504 / 超时 | 上游地址与实际 bind 不匹配；或并发槽位满（Strata 槽位=2） |
| 路由 5xx 但模型名存在 | `ready_targets=0`（托管副本 0）；注意 ready_targets 不随上游存活变化 |
| target 被覆盖 | `add-targets` 全量替换，须一次传全部 |
| 改访问策略没生效 | `PUT` 不接受 `access_policy`，走 `POST .../access` |
| 外部 provider 不通 | `0.0.0.0` 映射用 `172.17.0.1`，只 bind 回环/内网用该内网地址 |
| 经网关空 body / 400 | 自建 shim 未处理 `Transfer-Encoding: chunked` |
| Laya `/v1/analyze` 404 | 网关不透传，直连 `:8900` |

## 4. 事件加固相关（已验证）

- 工具管理页扩展工具排序 / MCP 编辑入口不可用，API 返回 `403 CUSTOM_TOOL_MANAGEMENT_DISABLED`：这是实例级安全策略（2026-11-15 事件），不是账号权限或 License 问题；Workspace 内已启用工具调用不受影响。**不要反复重试保存**，需恢复时按事件加固流程走审批。
- containment 单元 active/exited 属预期，不要擅自停用。

## 5. 迁移/升级后常见坑（代码推导）

- 新内核启动即 `image is not supported`：旧 `workspace-profiles.json` 含 `image` 等旧字段，需清理。
- 进 Studio 报「数据结构不符合要求」：工作区记录未补新字段（如 `workspace.json` 缺 `name`）。
- `config-port` 报 edge 未就绪：docx-rewriter 侧车未运行导致健康检查失败，先起侧车再切端口。
- 迁移后功能找不到数据：`runtime/**` 旧绝对路径未改写。

## 6. 升级受阻 / 能力缺失

- 无产品源码仓库 → 源码级 Diff、CI 集成无法完成（风险 R2），如实报告「受阻」。
- 未发现向量/RAG 服务 → RAG 类故障不适用（见 `rag-operations.md`）。

## 7. 升级 0.10.x 后文件面板 400 —— 内核缺 openat2（现场证实 2026-12-18）

- **症状**：Studio「资源-工作文件」面板 `tree?path=.&depth=1` 返回 `{"success":false,"ok":false,"error":"请求参数或配置不正确，请检查后重试。"}`，显示「重试目录」「当前没有可搜索文件」；后端不记 4xx 日志、服务端零痕迹；**命令执行不受影响**。
- **根因**：0.10.0 起双引擎 Sandbox 文件通道——`system-workspace-files` / `system-project-files` 常驻容器内 `sandbox-execd` 守护进程（静态 Go 二进制，无 libc 回退）——以 Linux **openat2(2)** 对 `/workspaces`、`/projects` 受限读写（厂商 0.10.0 文档 `runtime-layout` 原文）；openat2 于**内核 5.6** 引入，低于 5.6 的内核返回 ENOSYS → 全部文件能力被包成 400 通用文案。**≤ 0.9.x 无此依赖**。
- **验证**：`uname -r` < 5.6 即命中；`DOCKER_CONTEXT=ai-agent-sandbox docker exec <前缀>-system-workspace-files sh -c 'echo EXEC_OK'` 看沙箱 exec 是否存活；容器内 `ps` 可见 `/run/ai-agent/sandbox-execd-*  serve`。
- **处置**：升级内核 ≥ 5.6（推荐 ≥ 5.10 LTS）或更换满足要求的宿主；或向厂商索取回退版 sandbox-execd。**不要查数据层**——workspace 记录 / schema / 目录完整性与该故障无关（升级残留旧字段是另一独立故障模式，同样表现为 400，用记录 schema 校验区分）。
- **现场证据**：web-0001 离线环境（内核 `4.19.0-arm64-server`，ARM64）0.10.0.3 升级后出现全部上述症状，2026-12-18 闭环；文档站同步更新（`deploy/main` §1.2 内核要求与推荐发行版、`xinchuang` 专节、`config/upgrade` 升级前置检查）。
