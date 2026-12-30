# 本地实例升级 0.10.4 → 0.10.4.1（安全大版本，2026-12-30）

实例：`dev-a-next`（192.168.1.3:8060，amd64，internal TLS，SQLite 026）。
升级前：0.10.3（`ai-agent:20261222.1797915072-amd64`）+ ONLYOFFICE 9.4.0 r19-fonts3；**ONLYOFFICE 容器已于 12-24 OOM 退出（137），且 8061 经 Caddy 暴露公网 IP 219.142.87.233:8443、`JWT_ENABLED=false`**。
目标：**0.10.4.1**（`ai-agent:20261230.1798598706-amd64`）+ ONLYOFFICE **10.0.0-session.16-r19-fonts3** + Caddy 2.11.4-alpine；维护 CLI Deploy 0.6.28 / Image 0.5.65 / Software 0.8.2；客户端 CLI 0.2.57。

## 1. 升级路径依据

官方 0.10.4 升级指南：高优先级安全升级（ONLYOFFICE 10.0.0 修复 5 项高危 CVE），强制 HS256 JWT、Caddy 8443 严格白名单、`ai-agent-office-net` internal 隔离网络；**曾将 ONLYOFFICE 入口暴露至公网或不受控网段的实例禁止复用旧 9.4.0 数据卷与持久化目录，须干净重建**。SQLite 保持 026。0.10.4.1 为 0.10.4 的独立主镜像补丁（Playground ZIP 导入等），DB/Office 不变。

## 2. 预检与备份

- 四份 SHA256 与交付 `.sha256` 逐位一致（0.10.4 tar `9eead95a…`、component.json `1ef48045…`、ONLYOFFICE 10.0.0 tar `56fda9c5…`、0.10.4.1 tar `2c7c67ff…`）。
- 预检发现 ONLYOFFICE 已退出（137）→ `status healthy:false`；按官方安全条款先归档旧 9.4.0 持久化数据再干净重建。
- 备份：`backups/pre-0.10.4-security-*`（244M）：DB 一致性快照（quick_check ok，26 迁移）+ config/ + generated/ + installed-state + `onlyoffice-volumes-940.tar.gz`（postgresql/rabbitmq/redis）+ `onlyoffice-bind-dirs-940.tar.gz`，0700。

## 3. 执行

1. **CLI 升级**：Deploy 0.6.27→**0.6.28**、Image 0.5.64→**0.5.65**（npm 原前缀 `/root/.local`，SHA 核对一致）。
2. **JWT 与配置迁移**：`openssl rand -hex 32` 生成实例专属密钥写 `config/onlyoffice-jwt.secret`（600）与 `config/onlyoffice.env`（`JWT_ENABLED=true`、`JWT_HEADER=Authorization`、`JWT_IN_BODY=true`、`ALLOW_META_IP_ADDRESS=false`）；`ai-agent-topology.env` 补 `ONLYOFFICE_JWT_SECRET_FILE` / `ONLYOFFICE_JWT_HEADER`；`compose.product.yaml` 加 `ai-agent-dev-a-next-office-net`（internal: true）、edge/ai-agent 双网、onlyoffice 仅 office-net + cpus/mem_limit/pids_limit/cap_drop:[ALL]/最小 cap_add/tmpfs、ai-agent 只读挂载 secret；`Caddyfile` 8443 块按 0.6.28 模板改为 JSON 访问日志 + `path_regexp` 严格白名单（未命中 403），并移除公网 IP 监听。
3. **干净重建**：移除退出态 9.4.0 容器与 postgresql/rabbitmq/redis 卷、清空 onlyoffice bind 目录（旧数据已归档留证）；载入 10.0.0 / 0.10.4 / 0.10.4.1 镜像。
4. **逐服务切换**：`update-service onlyoffice`（10.0.0）→ 用 compose 重建 edge 到 office-net 解除交叉待办 → 收尾 onlyoffice 待办 → `update-service edge`（caddy:2.11.4-alpine）→ 按新 topology 重建 ai-agent 到 0.10.4 → `update-service ai-agent` 打 **0.10.4.1** 补丁。
5. **版本登记**：installed-state 0.10.3→**0.10.4.1**（改前备份）。

## 4. 验收

| 项 | 结果 |
|---|---|
| `verify --scope all` | **ok:true，22/22**（新增 `onlyoffice.jwt` 与 `onlyoffice.endpoint.security-boundary` 7 条阻断路径 403/404） |
| DB | quick_check ok，026 不变 |
| AllFonts.js | `cc7c4bbf…a3d5456` 与基线一致（18 名 / 32 文件） |
| `/downloads/cli.json` | 0.2.57 |
| 功能冒烟 | health 200 / 登录 200 / 工作空间 20 / files/tree success / 技能状态 / openapi 523 路径 |
| 回退材料 | 0.10.3 主镜像、r19 9.4.0 镜像、pre-0.10.4-security 全量备份；**官方不建议回退至 9.4.0**（移除不安全无 JWT 路径） |

## 5. 遗留

- 本机 strata 推理实例（18389/18390）已停（用户主动停机），invoke 冒烟 PENDING，与平台升级无关。
- 需按官方 §4 轮换可能暴露的外部 API Token / 管理员密码 / 模型凭据；旧 9.4.0 数据卷仅作审计归档，不得复用。
- 第二套测试环境 `dev-b-next` 当前仍为 0.10.1（此前降级测试），本次未动。
