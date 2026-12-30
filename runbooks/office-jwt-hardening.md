# 0.10.4 / 0.10.4.1 安全部署（ONLYOFFICE 10.0.0、HS256 JWT、隔离网络与白名单）

## 1 适用版本

- Product **0.10.4**（基准 `ai-agent:20261224.1798111365-<arch>`）与 **0.10.4.1**（推荐补丁 `ai-agent:20261230.1798598706-<arch>`）。
- 源版本：0.10.1（含 0.10.1.1）/ 0.10.2 / 0.10.3 及 0.10.x 私有增量；数据库保持 `026_retire_image_inspection`，**无跨库迁移**。
- 维护工具：Deploy **0.6.28** / Image **0.5.65** / Software 0.8.2；客户端与共享 CLI 0.2.56（`cli.json` 0.2.57）；平台基础沿用 `20261222.standard.1`（26 项）。

## 2 操作环境

- 主 Docker 引擎（default）+ 独立 Sandbox 引擎（双引擎）；宿主内核 **≥ 5.6**（openat2）。
- 操作者：部署管理员（宿主 root / 部署账号）；凭据与 JWT 密钥仅环境变量或 stdin，不进入 argv、日志、文档、聊天记录。

## 3 风险等级

- **HIGH**：0.10.4 为高优先级安全升级（ONLYOFFICE 10.0.0 修复 5 项高危 CVE，移除不安全无 JWT 路径）。
- 红线：旧 9.4.0 曾暴露公网/不受控网段的实例**禁止复用旧持久化卷**；官方**不建议回退至 9.4.0**；任何密钥/凭据明文外泄即中止并轮换。

## 4 前置条件

- 审批与维护窗口；活动 Turn、异步任务、文档编辑连接均为 0；磁盘容量充足（新 ONLYOFFICE 镜像约 1 GiB + 备份）。
- 0.10.1 起 HostDir 挂载已不支持；仍有旧挂载先按 `runbooks/upgrade.md` 迁移、更新 publishUrl.zip、卸载 inspectImage。
- 介质与校验：`sha256sum -c` 核对 0.10.4 完整包 / 0.10.4.1 单镜像 tar / ONLYOFFICE 10.0.0 tar / `component.json`；记录四服务镜像、容器 ID、启动时间、Sandbox 基线与 `AllFonts.js` SHA-256。

## 5 需要检查的信息

| 项 | 口径 |
|---|---|
| 旧 9.4.0 暴露面 | 检查 `generated/Caddyfile` 8443 站点块（是否含公网 IP / 多地址 / `0.0.0.0`）、`docker port edge`、宿主机公网 IP 与防火墙/安全组（8061/8443 是否对 `0.0.0.0/0` 放行）、有无 NAT/反代与不受控网段可达、`config/onlyoffice.env` 是否 `JWT_ENABLED=false`、旧日志有无 `checkPathTraversal`/`ExitCode 88`/异常来源；任一命中必须干净重建，纯内网可证明未暴露则保留卷 |
| 插件门禁 | 当前运行中的 ONLYOFFICE 是否具备 `officecli-1.0.156-session.16-r19`；0.10.1（r17）须先做 r17/r19 并存 |
| 容器与卷 | 容器健康状态（如已 Exited 137/OOM 按干净重建处理）、`onlyoffice_postgresql` / `onlyoffice_rabbitmq` / `onlyoffice_redis` 卷与 `onlyoffice/{data,logs,lib}` bind 目录 |
| 配置基线 | `config/deployment.env`、`generated/compose.product.yaml`、`generated/Caddyfile`、`generated/ai-agent-topology.env` |

## 6 具体操作

1. **升级维护 CLI 并备份**（0700，实例目录外）：DB 一致性快照、`config/`、`generated/`、`installed-state.json`；暴露过 9.4.0 的实例额外归档旧持久化卷与 bind 目录留证。
2. **r17→r19 插件并存**（仅 0.10.1/r17 源）：从 ONLYOFFICE 10.0.0 镜像提取 `officecli-1.0.156-session.16-r19` 拷入运行中旧容器（保留 r17），两版 `config.json` 均 200；`--force` 不绕过此门禁。
3. **JWT 与隔离网络迁移**：
   - `openssl rand -hex 32` 写 `config/onlyoffice-jwt.secret`（600），重写 `config/onlyoffice.env`：`JWT_ENABLED=true`、`JWT_SECRET`、`JWT_HEADER=Authorization`、`JWT_IN_BODY=true`、`ALLOW_PRIVATE_IP_ADDRESS=true`、`ALLOW_META_IP_ADDRESS=false`、`PLUGINS_ENABLED=false`、`WELCOME_PAGE_ENABLED=false`。
   - `generated/ai-agent-topology.env` 补 `ONLYOFFICE_JWT_SECRET_FILE=/run/ai-agent/onlyoffice-jwt.secret` 与 `ONLYOFFICE_JWT_HEADER=Authorization`。
   - `generated/compose.product.yaml` 按 Deploy 0.6.28 模板：新增 `ai-agent-<id>-office-net`（`internal: true`）；edge 与 ai-agent 双网（`ai-agent-net` + `ai-agent-office-net`），onlyoffice **仅 office-net**，加 `cpus` / `mem_limit` / `pids_limit` / `cap_drop:[ALL]` / 最小 `cap_add` / `tmpfs:/tmp:rw,noexec,nosuid,nodev`；ai-agent 只读挂载 JWT secret。
   - `generated/Caddyfile` 8443 块按 0.6.28 模板：JSON 访问日志 + `path_regexp` 严格白名单（未命中 403），移除公网地址监听。
4. **判定并处理旧 9.4.0 数据卷（二选一，不可跳过）**：判断对象是 ONLYOFFICE 的 HTTPS 入口（Caddy 8443 / 对外 8061 等），不限于「互联网映射」——公网 IP 直连、端口映射/NAT、公网反代/负载均衡、绑定全部网卡且存在公网/DMZ 路径、防火墙对 `0.0.0.0/0` 放行、暴露至办公网/共享 VPC 等不受控网段，或旧日志出现 `checkPathTraversal`/`ExitCode 88`/异常来源，任一命中即**必须干净重建**；能同时证明纯内网、无 NAT/反代、仅监听内网部署 IP、仅放行可信网段且日志无异常时，可保留原卷直接切镜像。**`docker rm` 只删容器不删卷**，随后 `compose up` 会按同名重挂旧卷（等于复用，违反官方禁令）；暴露路径须先保存日志与归档旧卷留证（0700，实例目录外），再显式 `docker rm` + `docker volume rm` 三个卷（postgresql/rabbitmq/redis）+ 清空 `onlyoffice/{data,logs,lib}`；字体卷随 10.0.0-fonts3 重建索引。该步只影响 ONLYOFFICE 自身持久化，不动 AI-Agent 主库/工作空间/技能/Agent/模型；拿不准按「暴露过」处理。
5. **逐服务切换**：ONLYOFFICE 10.0.0 → edge `caddy:2.11.4-alpine` → ai-agent 0.10.4 → ai-agent **0.10.4.1** 补丁。
6. **凭据轮换与清理**：轮换可能暴露的 API Token、管理员密码与外部模型凭据；删除临时测试 Workspace、无引用旧镜像与被替代旧快照，保留本轮停服快照。

## 7 实际命令

```bash
# 审批 + 备份 + dry-run 预演 → 再执行
umask 077
SECRET="$(openssl rand -hex 32)"
printf '%s\n' "$SECRET" > "$ROOT/config/onlyoffice-jwt.secret"; chmod 600 "$ROOT/config/onlyoffice-jwt.secret"
cat > "$ROOT/config/onlyoffice.env" <<EOF
JWT_ENABLED=true
JWT_SECRET=$SECRET
JWT_HEADER=Authorization
JWT_IN_BODY=true
ALLOW_PRIVATE_IP_ADDRESS=true
ALLOW_META_IP_ADDRESS=false
PLUGINS_ENABLED=false
WELCOME_PAGE_ENABLED=false
EOF
chmod 600 "$ROOT/config/onlyoffice.env"; unset SECRET

DOCKER_CONTEXT=default ai-agent-deploy update-service onlyoffice --image onlyoffice-agent:10.0.0-session.16-r19-fonts3-20261224.1798113206-amd64 --config "$CFG" --json --yes
DOCKER_CONTEXT=default ai-agent-deploy update-service edge --image caddy:2.11.4-alpine --config "$CFG" --json --yes
DOCKER_CONTEXT=default ai-agent-deploy update-service ai-agent --image ai-agent:20261230.1798598706-amd64 --config "$CFG" --json --yes
DOCKER_CONTEXT=default ai-agent-deploy verify --config "$CFG" --scope all --json
```

## 8 预期结果

- 四服务运行健康；`verify --scope all` **22/22**（新增 `onlyoffice.jwt`、`onlyoffice.endpoint.security-boundary`）。
- 8443 危险路径（`/docbuilder`、`/ConvertService.ashx`、`/coauthoring/CommandService.ashx`、`/ai-proxy`、`/info/info.json`、`/internal/cluster/inactive`、`/welcome/`）全员 403/404；ONLYOFFICE 容器内无法连接公网与 quse-gateway。
- DB 026 `quick_check` ok；`AllFonts.js` 18 名 / 32 文件且 SHA-256 与升级前一致；浏览器打开、编辑、保存、重开 Word/Excel/PPTX 与中文 PDF 导出正常。

## 9 验收标准

- `onlyoffice.jwt` 通过（容器 ENV 与 `/etc/onlyoffice/documentserver/local.json` 一致且与 `onlyoffice-jwt.secret` 匹配）。
- `onlyoffice.endpoint.security-boundary` 7 条阻断路径通过；`onlyoffice.fonts` / `onlyoffice.plugin` / gzip+Vary 通过。
- `PRAGMA quick_check` ok、026 不变；`/downloads/cli.json` 0.2.57；登录、工作空间、文件树、技能状态冒烟全过。
- `installed-state.json#productVersion` 对齐 `0.10.4.1`；无明文密钥出现在日志或文档（关键字命中 0）。

## 10 失败处理

- **插件门禁失败**：先完成 r17/r19 并存与两版 config.json 200 验证，禁止 `--force` 强推。
- **ONLYOFFICE 502 且形成待办**：edge 尚未接入 `ai-agent-office-net`；先按新 compose 重建 edge 到 office-net，再重跑 `update-service onlyoffice` 原命令收尾待办。
- **主服务 `ONLYOFFICE_JWT_HEADER differs`**：运行中的旧主服务容器 env 未更新；按新 `ai-agent-topology.env` 重建 ai-agent 到 0.10.4 后再打 0.10.4.1 补丁。
- **401/403 或凭据疑似泄露**：立即停止操作、轮换密钥与凭据并升级安全事件，不猜不重试。

## 11 回滚步骤

- 官方**不建议回退至 9.4.0**（移除不安全无 JWT 路径）；确需紧急回退：按 `runbooks/rollback.md` 用备份恢复原 `config/`、`generated/Caddyfile`、数据库快照与旧镜像，并**立即通过防火墙阻断 ONLYOFFICE 端口的公网访问**。
- 仅 0.10.4.1 补丁失败时：用单镜像 `update-service ai-agent --rollback --image ai-agent:20261224.1798111365-amd64` 回退至 0.10.4 基准（安全迁移保留）。
- **降到 0.10.1 / 0.10.1.1 的反向插件并存**：若报 `AI Agent requires ONLYOFFICE plugin officecli-1.0.156-session.16-r17`，目标主镜像要求 r17、当前 Office 只有 r19。**优先从旧 9.4.0/r17 容器（含 Exited）直接 `docker cp` 拷出 `officecli-1.0.156-session.16-r17` 目录**（旧容器已删才用 `docker create <r17 镜像>` 提取），拷入运行中的 r19 容器并存，确认两版 `config.json` 均 200 后按「主服务→ONLYOFFICE」顺序降级；禁止 `--force`；若源为 0.10.4，须先按备份恢复 0.10.1 兼容的 `config/`、`generated/Caddyfile`、compose 与数据库快照。
- **容器与卷已全部删除时**：`update-service` 门禁会在运行中 Office 容器内 HTTP 探测插件，容器已删必然报同样的 r17 错误（根因是**无运行中的 Office 容器**，不是缺插件）；`install` 在 `installed-state#phase=installed` 时直接返回 `changed:false` 且要求 `verify` 通过，也不能重装。正确做法是用 **`ai-agent-deploy apply --release <目标版本 release.json> --config <CFG> --dry-run` → 去掉 `--dry-run` 执行**，一次恢复四服务：`apply` 的 preflight 直接检查候选 ONLYOFFICE 镜像内插件目录（离线容器），不依赖运行中的 Office。若 SQLite 卷也删了，先恢复数据库快照再 apply（否则空库迁移到 026、原数据丢失）；ARM64 0.10.1 目标为 `ai-agent:20261219.1797722934-arm64` + `onlyoffice-agent:9.4.0-session.16-r17-fonts3-20261219.1797723106-arm64`（`handoffs/0.10.1-linux-arm64/deployment-docs/release.json`）。备选：`docker compose up -d --no-deps onlyoffice` 先拉起 r17 Office，再通过插件门禁后跑 `update-service ai-agent`。

## 12 操作记录

记录：审批与窗口、旧 9.4.0 暴露面判定、备份路径与摘要、JWT 密钥生成时间与指纹（不含密钥值）、r17/r19 并存证据、逐服务切换 from/to 与 operationId、`verify` 22/22 原文、凭据轮换清单、清理清单与回退锚点。密钥、token、密码不写入文档。
