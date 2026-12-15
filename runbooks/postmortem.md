# 故障复盘 Runbook（无指责）

> 证据：`references/reliability-engineering.md`、`runbooks/incident-response.md`、`ENGINEERING_STANDARDS.md`。复盘为只读分析活动；改进项实施须另行审批。生产默认只读。

## 1 适用版本

- 适用于 Product 0.10.0 / 0.10.0.3（见 `manifest.yaml#compatibility`）的生产事件；知识包自身问题按 Release Notes 回滚流程。
- SEV1/SEV2 必须复盘；SEV3 可选；SEV4 记录即可（ASSUMED 分级，须 owner 确认）。

## 2 操作环境

- 输入：事件时间线、探针结果、资源水位、错误分布、四级 ID、变更记录、审批单、备份与回滚点。
- 输出：复盘报告 + 改进项清单；写入证据账本与 SLI 口径，不写入个人/敏感数据。

## 3 风险等级

- LOW（只读分析）；涉及日志/转储导出时须脱敏并受控保管；不得在复盘会上暴露 Token/密码。

## 4 前置条件

- 事件已恢复或已进入稳定缓解；现场证据已固化；参与人包括平台 owner、值班、相关应用 owner。

## 5 需要检查的信息

- 检测来源（探针/告警/用户）、首条错误时间、 ceased 时间、影响面（用户数/功能/时长）、四级 ID 样本。
- 变更窗口内是否有发布/模型切换/参数调整；事件加固单元状态是否变化。
- MTTR 四段时间：发现、诊断、修复、验证。

## 6 具体操作

1. 还原时间线（事实优先，标注每条证据状态）。
2. 判定 SEV 与影响面；区分根因与贡献因素。
3. 计算 MTTR 与错误预算消耗（有 SLI 数据时）。
4. 列出"检测缺口 / 诊断缺口 / 恢复缺口"。
5. 生成改进项：每项含措施、owner、截止日、验收指标、验证方式。
6. 与 `references/reliability-engineering.md` 的 SLI 口径对齐，更新证据账本。

## 7 实际命令

```bash
# 只读取证示例（占位符来自授权台账）
DOCKER_CONTEXT=default ai-agent-deploy status --config "$INSTANCE_CONFIG" --json
systemctl is-active ai-agent-incident-containment-20261115.service
docker logs --tail 200 ai-agent-dev-a-next-server
```
> 日志仅本地分析；按 `requestId` 串联，不向外部系统发送。

## 8 预期结果

- 时间线完整、根因有证据、MTTR 可计算（或明确 PENDING）、改进项有 owner 与验收标准。
- 无敏感信息外泄；无"未演练却写通过"的表述。

## 9 验收标准

- [ ] SEV 与影响面记录完整；四级 ID 证据可复核。
- [ ] 每个改进项有状态与截止日；未关闭项进入迭代路线图。
- [ ] 复盘结论与 SLI/证据账本一致。

## 10 失败处理

| 现象 | 处置 |
|---|---|
| 证据缺失（无日志/无变更记录） | 标 PENDING，列为"检测/留痕缺口"改进项，不猜测根因 |
| MTTR 无法计算 | 记录缺失时间点，改进告警与记录机制 |
| 复盘中发现未审批变更 | 上报 owner，按合规流程处理，不在复盘会内追责个人 |

## 11 回滚步骤

- 复盘本身不产生变更；若改进项涉及回滚配置/模型，另走 `runbooks/rollback.md`、`runbooks/modelops.md` 并重新审批。

## 12 操作记录

| 时间 | 事件 ID | SEV | MTTR(分钟) | 根因 | 改进项数 | 复盘人 | 证据路径 |
|---|---|---|---|---|---|---|---|
| | | | | | | | |
