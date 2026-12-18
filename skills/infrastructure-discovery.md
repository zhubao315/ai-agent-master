# Skill Card — Infrastructure Discovery

- **触发**：接手未识别环境、升级/迁移前、容量评估前、故障定位前。
- **事实源**：`scripts/discovery/discover.py`（只读采集）、`scripts/check-dependencies/check.py`（依赖与内核门槛机械判定）、`references/infrastructure-discovery.md`（字段口径）。
- **输出**：`examples/discovery-report.md` 格式的报告；每项标注 VERIFIED / CODE_DERIVED / PENDING / NOT_APPLICABLE，并把"采集事实"与"推测"分列。
- **证据要求**：OS/CPU/内存/磁盘/网络、Docker/K8s/容器运行时、GPU/CUDA/驱动/显存、模型服务与 API Gateway、Agent Runtime/MCP、DB/缓存/MQ、外部连通性。
- **门禁**：默认只读；端点探测需 `DISCOVERY_PROBE_ENDPOINTS=1` 且经审批；不得把端口开放写成服务健康。**内核门槛**：Product 0.10.x 要求宿主内核 ≥ 5.6（Sandbox 文件通道 openat2 依赖），`check.py` 判 `kernel.level=fail` 时必须阻断安装/升级（≤ 0.9.x 无此要求；见 `references/troubleshooting.md` §7）。
- **禁止**：不得输出凭据、Token、内网拓扑；不得凭端口推断组件版本。
