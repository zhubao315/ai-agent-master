"""需求输入校验与澄清问题生成（Round 02）。

目标：
- 缺关键参数时不静默假设，明确生成最少必要澄清问题。
- 识别互相冲突或不合理的需求，但不无理由拒绝初步估算。
- 用户提供的硬件规格与数据库冲突时标注冲突，不覆盖数据库。
"""

from __future__ import annotations

from typing import Any


def validate_request(
    *,
    model_id: str | None = None,
    accelerator_id: str | None = None,
    concurrency: int | None = None,
    online_users: int | None = None,
    requests_per_minute_per_user: float | None = None,
    input_tokens: int | None = None,
    output_tokens: int | None = None,
    precision: str | None = None,
    latency_sla: str | None = None,
    budget: float | None = None,
    servers: int | None = None,
    user_memory_gb: float | None = None,
    hardware_record: dict[str, Any] | None = None,
    hardware_catalog: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """返回 missing / unreasonable / conflicts / assumptions / clarification_questions。"""
    missing: list[str] = []
    unreasonable: list[str] = []
    conflicts: list[str] = []
    assumptions: list[str] = []
    questions: list[str] = []

    if not model_id:
        missing.append("model_id")
        questions.append("请提供明确的目标模型 ID 或权重文件信息。")
    if concurrency is None and online_users is None:
        missing.append("concurrency 或 online_users")
        questions.append("请确认 50 是同时生成请求，还是在线用户数？")
    if online_users is not None and requests_per_minute_per_user is None:
        missing.append("requests_per_minute_per_user")
        questions.append("1000 在线用户不能等价为 1000 QPS，请补充每用户每分钟请求数与平均延迟。")
    if input_tokens is None:
        missing.append("input_tokens")
        questions.append("请提供平均输入 Token 长度（如 512、2K、32K）。")
    if output_tokens is None:
        missing.append("output_tokens")
        questions.append("请提供平均输出 Token 长度（如 128、512、1K）。")
    if not precision:
        assumptions.append("precision 未指定，初步估算按 BF16 权重 + FP8 KV 处理。")

    if latency_sla and budget is not None and budget <= 0:
        unreasonable.append("预算为 0 但存在 SLA 要求，无法同时满足。")
    if latency_sla and concurrency is not None and concurrency >= 500 and "极低" in latency_sla:
        unreasonable.append("500 以上并发叠加极低延迟目标，需要实测压测确认，不能用理论估算承诺。")
    if budget is None:
        assumptions.append("未提供预算，成本项留空，不生成报价。")
    if servers is None:
        assumptions.append("未提供可用服务器数量，节点数为理论建议。")

    if accelerator_id and hardware_catalog is not None:
        known_ids = {
            str(record.get("id") or record.get("accelerator_id") or "")
            for record in hardware_catalog
        }
        if accelerator_id not in known_ids:
            conflicts.append(f"加速器型号 {accelerator_id!r} 不在硬件数据库中，规格与兼容性均为 unknown。")

    if accelerator_id and hardware_record:
        official = hardware_record.get("memory_capacity_gb")
        if isinstance(user_memory_gb, (int, float)) and isinstance(official, (int, float)):
            if abs(float(user_memory_gb) - float(official)) / float(official) > 0.05:
                conflicts.append(
                    f"用户声称显存 {user_memory_gb}GB 与数据库 {official}GB 偏差超过 5%；以官方/已核验数据为准。"
                )
        if str(hardware_record.get("confidence", "D")).upper() == "D":
            conflicts.append(f"{accelerator_id} 规格为 D 级未验证数据，不能作为生产采购依据。")

    if model_id and model_id.lower().endswith(("embedding", "reranker")):
        unreasonable.append("Embedding/Reranker 不是生成式 LLM，不应套用 Decoder KV Cache 容量公式。")

    return {
        "model_id": model_id,
        "accelerator_id": accelerator_id,
        "missing": missing,
        "unreasonable": unreasonable,
        "conflicts": conflicts,
        "assumptions": assumptions,
        "clarification_questions": questions,
        "blocking": bool(missing or unreasonable or conflicts),
        "note": "blocking=true 表示不应直接给出确定性结论；可给带假设的初步估算。",
    }
