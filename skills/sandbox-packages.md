# Skill Card — Sandbox Extension Packages

- **触发**：沙箱扩展包、shared software、python-pptx / python-docx / openpyxl、Python 包 / Node 包、装包、离线 wheel、老容器 `ModuleNotFoundError`、Profile 勾选后新建可用但老容器报错。
- **事实源**：`references/shared-software.md`、`runbooks/sandbox-packages.md`；**必须**读在线文档 `https://zhubao315.github.io/ai-agent-master/docs/deploy-ops/config/sandbox/python-pptx/`（启用、离线 wheel、老容器补装）与 `.../custom-packages/`（从零发布）。
- **输出**：判定结果（包是否已在 catalog）、启用/发布方案、新容器与老容器验收、回滚方案。
- **证据要求**：`software/catalog.json` 的 `entries` 与对象 `payload/`、`workspace-profiles.json` 的 `software`、容器内 `import` 实测、`runtimeAbi` 与 wheel ABI 一致。
- **门禁**：Profile 与包变更为 MEDIUM；改 Profile 只影响新容器，老容器需页面保存软件选择 / refresh-software / 原地补装；生产操作需审批与备份。
- **禁止**：不得只 `find packages/python/` 就判定"没装"（内容寻址对象不按包名存放）；不得在断网沙箱在线 `pip install`；不得用错 ABI 的 wheel；不得输出密钥/Token。
