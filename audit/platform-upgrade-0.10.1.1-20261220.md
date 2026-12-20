# 本地实例升级 0.10.1.1 与优化对齐记录（2026-12-20）

实例：`dev-a-next`（192.168.1.3:8060，internal TLS，SQLite，sandbox 独立引擎）。
分发源：`/data/ai-agent-product-distribution/`（handoff 0.10.1 + components 0.10.1.1）。

## 1. 升级前事实盘点

- 实例实际已处于 0.10.1 系列：DB 026（2026-12-19T11:55:49Z 迁移）、ONLYOFFICE r17-fonts3、
  system-static-preview 容器在位、hostdir 迁移有备份；但主镜像为厂商内部构建
  `ai-agent:20261219.1797680176-amd64`（非正式版，源码 3aceb692… ≠ 官方 0.10.1 的 3334126e…）。
- 12-19 操作者未完成工具维护两步（publishUrl 更新、inspectImage 卸载）。
- 按厂商口径「已有 0.10.1 / 026 实例可直接应用 0.10.1.1」执行主镜像补丁直更。

## 2. 预检与备份

| 项 | 结果 |
|---|---|
| 0.10.1.1 tar sha256 | `04490777…` 与 component.json 一致 OK |
| 3 个维护 CLI tgz sha256 | 全部 OK |
| HostDir 遗留字段扫描（workspace.json） | 空 |
| 活动任务 / pending | 0 / 无，acceptance=idle |
| AllFonts.js 基线 | `cc7c4bbf…a3d5456`（升级后复核不变） |
| 备份 | `backups/pre-0.10.1.1-20261220-165106/`：DB 一致性快照（quick_check ok，26 迁移）+ deployment.env + generated/ + installed-state + catalog + 容器基线 |

## 3. 执行（全程官方流程）

1. 维护 CLI：Deploy 0.6.22→**0.6.27**、Image 0.5.54→**0.5.64**、Software 0.8.0→**0.8.2**
   （npm 装至 `/root/.local` 原前缀；旧 `/data/host-tools` 树保留可回退）。
2. `ai-agent-deploy update-service ai-agent --image <0.10.1.1 tar>` →
   **`ai-agent:20261220.1797744166-amd64`**，stage=verified，自动保存 stop-service DB 快照。
3. docx-rewriter 不在 update-service 服务清单 → `DOCX_REWRITER_IMAGE` env 对齐新 tag +
   仅重建该服务（--no-deps），healthy。
4. publishUrl 工具：从完整包提取 zip，sha256 与厂商指南给定值
   `bc7b5b5f…` 逐位一致 → `update-tool` 成功（快照 `backups/tool-4fc5745b/`），定义含 unpublishDirectory。
5. inspectImage 退役：停服 → 备份工具目录+注册库+agenthub（`backups/tool-uninstall-inspectImage-*/`）→
   离线维护容器 `manage-tools uninstall inspectImage --yes` → `{"ok":true}` → 启动；注册库 8→7。

## 4. 验收

- 5 容器全 healthy；`deploy status` healthy/idle/无 pending。
- 主库 `PRAGMA quick_check` ok；迁移 26/026；AllFonts 哈希与基线一致。
- 功能冒烟 7/7：health / 登录 / 工作空间 20 / 文件树 200 success / 技能状态 / 私有库 / 版本口径。
- `verify --scope all` 初始 19/20（唯一失败 edge.endpoint.crt-policy，见 §5.2 已修复 → **20/20**）。
- 回退材料：旧镜像 `20261219.1797680176` 在盘 + DB 快照 + 工具备份 + `update-service --rollback`。

## 5. 优化对齐（同日）

### 5.1 browser 工具包对齐 0.10.1 bootstrap
7 个已装工具包与 0.10.1 完整包 bootstrap/tools/*.zip 逐文件哈希比对：6 个 OK，
**browser 3 文件过时**（tool.json / README.md / model-output.mjs；新版含会话管理语义、
waitUntil 枚举、modelExposure direct）。经官方 `update-tool --sha256 ab4ecaaf…` 更新，
注册库与磁盘包复核一致（direct / waitUntil / closeSession 均在位）。

### 5.2 edge.endpoint.crt-policy 对齐厂商模板（存量差异关闭）
根因：现网 `generated/Caddyfile` 为旧版 CLI 渲染（/crt/* 对外分发内部 CA 信任文件），
而 Deploy 0.6.27 模板 `tool/edge/client-trust.caddy` 在 internal 模式要求
`@clientTrustFiles path /crt /crt/* → respond 404`；`layout()` 以 wx 写文件，
update-service 不会重渲染，故存量漂移。
处置：**精准替换**信任块为厂商新模板 2 行 404 块，保留两处现场定制
（20261115 incident-containment：plugin.embed 410 + api/admin/tools 403；docx-rewriter 通道路由）。
容器内 `caddy validate` Valid → `caddy reload` 热重载（零停机）。
探测：/crt/root.crt 404、/crt/ 404、/api/health 200、docx channel 400（路由在位）、首页 302。
`verify --scope all` → **ok:true，20/20 全过**（本实例首次全绿）。EV-20261214-02 记录的存量差异关闭。

### 5.3 installed-state.json 版本登记对齐
CLI 无 productVersion 维护命令（update-service 不改写）。按 component.json 权威值
`"product": "0.10.1.1"` 手工对齐 0.10.0→0.10.1.1（备份 `installed-state.pre-productVersion-fix.json`），
`deploy status` 复核正常读取（healthy/idle）。

### 5.4 技能侧同步（同日完成，见 install-verification.md）
- ai-agent-master 2.3.1（`7ba7ec44…`）与 gdmp-master 2.1.0（`d4b7093a…`）Skillshub 私有库 +
  全部工作区副本（assistant / ops-master-src）四方哈希一致，state 全 same。
- ops-master agent 包重打包（200，18721B）+ 描述/OPS-GUIDE 版本表对齐 2.3.1/2.1.0。
- ops-master 冒烟 invoke（0.10.1.1 运行时，modelId=qwen4-35b-a3b 覆盖）completed，3/3 检查点 PASS
  （含 agent 自行 VERIFIED 确认 SKILL.md「内核门槛（Product 0.10.x）」节在位）。

## 6. 三轮验证结论（功能 / 合规 / 安全）

- **功能**：冒烟 7/7 + verify 20/20 + ops-master invoke 3/3 → PASS。
- **合规**：哈希四方一致、两技能仓已推送且干净、回退材料在位、OPS-GUIDE 无旧版本残留 → PASS。
- **安全**：匿名探测 agenthub/skillshub/workspaces 全 401、host-files 404、admin/tools 403（edge 现场策略）、
  inspectImage 已退役、无明文凭据落盘、私钥 600 / 备份 700 / deployment.env 600 → PASS。

## 7. 遗留与待决（不阻塞）

- 共享软件增量（jre8 1.8.0_472 / blender 5.0.1 新增，mini-gdmp 1.7.3 / ai-agent-cli 0.2.50 更新）
  指南口径「按需」，实例软件目录仍为旧 22 项基线；现场自定义 python-docx/pptx 按指南保留。
- 宿主用户 CLI ai-agent 0.2.42（0.2.50 随共享软件包交付）。
- `me` 账号密码曾在对话中出现，轮换建议仍有效。
- 磁盘 90%（181G 可用）：0.8.6/0.8.7 handoff ~28GB、旧 0.9.x 备份 ~250MB、
  两代前镜像（20261210 1.54GB / 旧 onlyoffice 7GB）为候选清理项，需用户决策。
