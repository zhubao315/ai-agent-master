# Skill Card — GPU & AI Capacity Engineering

- **触发**：模型能否装入、并发/上下文规划、显存不足诊断、多模型竞争、扩容决策。
- **事实源**：`scripts/capacity/estimate.py`（确定性计算）、`references/gpu-capacity-engineering.md`（公式与假设）、`examples/capacity-report.md`。
- **输出**：权重显存、KV Cache、安全余量、最大并发上下文、最小/推荐/生产配置 + 假设 + 置信度。
- **证据要求**：参数量、量化位宽、层数/KV 头数/head_dim、上下文长度、并发、单卡显存、推理框架开销。缺项标 ASSUMED 并降低置信度。
- **门禁**：不在此机启动新推理负载做验证（R7）；估算不得写成 SLA。
- **禁止**：不得用瞬时显存空闲推导可新增实例；不得省略 TTFT/TPOT 的口径。
