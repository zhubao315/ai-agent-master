"""容量规划编排：权重 + KV + 运行时 + 并发 + 加速器约束。

输出为可序列化字典；置信度取所有输入中最弱一级（A > B > C > D）。
没有实测吞吐/时延数据时，只给出显存下界，明确不承诺 SLA。
"""

from __future__ import annotations

import math
from typing import Any

from .concurrency import calculate_concurrency
from .kv_cache import calculate_kv_cache
from .model_memory import calculate_weight_memory
from .data import index_by

CONFIDENCE_RANK = {"A": 4, "B": 3, "C": 2, "D": 1}


def _weakest(*levels: str) -> str:
    usable = [str(level).upper() for level in levels if str(level).upper() in CONFIDENCE_RANK]
    if not usable:
        return "D"
    return min(usable, key=lambda level: CONFIDENCE_RANK[level])


def _require(record: dict[str, Any] | None, key: str, label: str) -> Any:
    if record is None:
        raise ValueError(f"{label} 未找到")
    if key not in record:
        raise ValueError(f"{label} 缺少 {key}")
    return record[key]


def plan_capacity(
    *,
    model: dict[str, Any],
    hardware: dict[str, Any],
    precision: str = "BF16",
    kv_dtype: str = "BF16",
    input_tokens: int = 4096,
    output_tokens: int = 1024,
    concurrent_requests: int | None = None,
    online_users: int | None = None,
    requests_per_minute_per_user: float | None = None,
    avg_latency_s: float | None = None,
    model_share: float = 1.0,
    calls_per_request: float = 1.0,
    retry_rate: float = 0.0,
    prefix_tokens: int = 0,
    runtime_overhead_ratio: float = 0.10,
    safety_fraction: float = 0.10,
    accelerators_per_node: int | None = None,
    measured_decode_tps_per_accelerator: float | None = None,
    measured_prefill_tps_per_accelerator: float | None = None,
) -> dict[str, Any]:
    """生成单模型容量方案；不编造缺失的吞吐/时延数据。"""
    warnings: list[str] = []
    notes: list[str] = []

    if concurrent_requests is None:
        if online_users is None or requests_per_minute_per_user is None:
            raise ValueError("必须提供 concurrent_requests，或同时提供 online_users 与 requests_per_minute_per_user")
        concurrency = calculate_concurrency(
            online_users=online_users,
            requests_per_minute_per_user=requests_per_minute_per_user,
            model_share=model_share,
            calls_per_request=calls_per_request,
            retry_rate=retry_rate,
            avg_latency_s=avg_latency_s,
            avg_input_tokens=input_tokens,
            avg_output_tokens=output_tokens,
        )
        if concurrency.active_requests is None:
            raise ValueError("未提供 active_requests_override 或 avg_latency_s，无法确定目标并发")
        active = int(math.ceil(concurrency.active_requests))
        concurrency_dict = concurrency.as_dict()
        warnings.extend(concurrency.warnings)
    else:
        active = int(concurrent_requests)
        concurrency_dict = {
            "active_requests": active,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "request_rate_qps": None,
            "model_request_rate_qps": None,
            "input_token_rate": None,
            "output_token_rate": None,
            "formula": "调用方直接指定 simultaneous active requests",
            "warnings": ["直接指定并发数时未区分在线用户数；请确认 50 是同时生成请求还是在线用户"],
        }
        warnings.extend(concurrency_dict["warnings"])

    weight = calculate_weight_memory(model, precision)
    kv = calculate_kv_cache(
        model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        concurrent_requests=active,
        dtype=kv_dtype,
        prefix_tokens=prefix_tokens,
    )

    runtime_bytes = round(weight.total_bytes * runtime_overhead_ratio)
    total_required_bytes = weight.total_bytes + kv.total_bytes + runtime_bytes

    memory_capacity_bytes = hardware.get("memory_capacity_bytes")
    if memory_capacity_bytes is None:
        memory_gb = _require(hardware, "memory_capacity_gb", str(hardware.get("accelerator_id")))
        memory_capacity_bytes = float(memory_gb) * 1_000_000_000
    usable_per_accelerator = memory_capacity_bytes * (1.0 - safety_fraction)
    if usable_per_accelerator <= 0:
        raise ValueError("safety_fraction 必须小于 1")

    n_memory = math.ceil(total_required_bytes / usable_per_accelerator)
    n_memory = max(1, n_memory)
    if n_memory > 1:
        warnings.append(
            f"单卡可用 {usable_per_accelerator / 1_000_000_000:.1f}GB 小于总需求，至少需要 {n_memory} 张；"
            "多卡切分还需验证 TP/PP/EP 拓扑与框架支持"
        )

    n_throughput = None
    n_prefill = None
    if measured_decode_tps_per_accelerator:
        required_output_tps = active * output_tokens  # 粗上限：假设全部同时处于 Decode
        n_throughput = math.ceil(required_output_tps / measured_decode_tps_per_accelerator)
        notes.append("Decode 约束按全部活跃请求同时生成 Token 的保守上限估算")
    else:
        warnings.append("缺少 measured_decode_tps_per_accelerator，无法计算 Decode 吞吐约束")
    if measured_prefill_tps_per_accelerator:
        required_input_tps = active * input_tokens
        n_prefill = math.ceil(required_input_tps / measured_prefill_tps_per_accelerator)
    else:
        warnings.append("缺少 measured_prefill_tps_per_accelerator，无法计算 Prefill 吞吐约束")
    if not (measured_decode_tps_per_accelerator and measured_prefill_tps_per_accelerator):
        warnings.append("厂商标称峰值算力/显存带宽不能直接换算 Token/s；必须用实测 Benchmark 校准")

    known_bounds = [n_memory, n_throughput or 0, n_prefill or 0]
    lower_bound = max(known_bounds)
    final_count = lower_bound if measured_decode_tps_per_accelerator and measured_prefill_tps_per_accelerator else None
    if final_count is None:
        warnings.append(
            f"显存下界为 {n_memory} 张；未在吞吐/SLA 约束下确认，不能作为最终卡数或 SLA 承诺"
        )

    per_node = accelerators_per_node or hardware.get("accelerators_per_node")
    nodes = math.ceil(final_count / per_node) if final_count and isinstance(per_node, int) and per_node > 0 else None
    if nodes is None:
        warnings.append("缺少 accelerators_per_node，无法计算服务器节点数")

    confidence = _weakest(
        model.get("confidence", "D"),
        hardware.get("confidence", "D"),
        "C" if not (measured_decode_tps_per_accelerator and measured_prefill_tps_per_accelerator) else "B",
    )

    bom = {
        "accelerators": {
            "count_lower_bound": n_memory,
            "count_with_throughput_and_sla": final_count,
            "model_id": model.get("model_id"),
            "hardware_id": hardware.get("accelerator_id"),
            "precision": precision,
            "kv_dtype": kv_dtype,
            "tensor_parallel": None,
            "pipeline_parallel": None,
            "data_parallel": None,
            "note": "TP/PP/DP 需按推理框架与拓扑约束单独验证，计算器不做拓扑可行性承诺",
        },
        "servers": {"count": nodes, "accelerators_per_node": per_node},
        "cpu": None,
        "system_memory_gb": None,
        "local_nvme": None,
        "network": {
            "intra_node": hardware.get("interconnect"),
            "interconnect_bandwidth_gbps": hardware.get("interconnect_bandwidth_gbps"),
            "external": "待按拓扑与流量测算，不使用未经核验的带宽数字",
        },
        "power": {
            "accelerator_watts": hardware.get("power_watts"),
            "rack_power": None,
        },
        "storage": {
            "model_weights_gb": round(weight.total_gb, 3),
            "note": "权重存储不含数据集、日志、备份与多版本副本",
        },
        "cost": {"capex": None, "annual_opex": None, "tco_3y": None, "note": "价格必须来自实际询价或用户输入"},
    }

    return {
        "module": "llm-capacity-planner",
        "version": "2.1.0",
        "confidence": confidence,
        "confidence_scale": "A=官方/官方实测, B=可复现第三方实测, C=理论估算, D=未验证",
        "requirements": {
            "model_id": model.get("model_id"),
            "hardware_id": hardware.get("accelerator_id"),
            "precision": precision,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "concurrent_requests": active,
            "prefix_tokens": prefix_tokens,
            "runtime_overhead_ratio": runtime_overhead_ratio,
            "safety_fraction": safety_fraction,
        },
        "weights": weight.as_dict(),
        "kv_cache": kv.as_dict(),
        "memory": {
            "runtime_bytes": runtime_bytes,
            "total_required_bytes": total_required_bytes,
            "total_required_gb": round(total_required_bytes / 1_000_000_000, 3),
            "usable_per_accelerator_gb": round(usable_per_accelerator / 1_000_000_000, 3),
            "memory_bound_accelerators": n_memory,
        },
        "concurrency": concurrency_dict,
        "throughput": {
            "decode_bound_accelerators": n_throughput,
            "prefill_bound_accelerators": n_prefill,
            "combined_lower_bound": lower_bound,
            "final_accelerators": final_count,
        },
        "bom": bom,
        "sources": {
            "model": model.get("source_url"),
            "hardware": hardware.get("source_url"),
        },
        "notes": notes,
        "warnings": warnings + kv.warnings + weight.notes,
    }


def build_lookup(model_records: list[dict[str, Any]], hardware_records: list[dict[str, Any]]) -> tuple[dict, dict]:
    return index_by(model_records, "model_id"), index_by(hardware_records, "accelerator_id")


def plan_multi_model(
    entries: list[dict[str, Any]],
    *,
    hardware: dict[str, Any],
    safety_fraction: float = 0.10,
) -> dict[str, Any]:
    """多模型容量粗算：逐模型求显存下界后相加。

    V1.2 不做权重/KV 共享、动态调度或资源争抢模拟；该结果只用于“独占资源上界”初估。
    """
    results: list[dict[str, Any]] = []
    for index, entry in enumerate(entries):
        model = entry.get("model")
        if not isinstance(model, dict):
            raise ValueError(f"entries[{index}].model 必须是模型字典")
        result = plan_capacity(
            model=model,
            hardware=hardware,
            precision=entry.get("precision", "BF16"),
            kv_dtype=entry.get("kv_dtype", "FP8"),
            input_tokens=int(entry.get("input_tokens", 4096)),
            output_tokens=int(entry.get("output_tokens", 1024)),
            concurrent_requests=int(entry.get("concurrent_requests", 1)),
            safety_fraction=safety_fraction,
        )
        results.append(
            {
                "model_id": model.get("model_id"),
                "memory_bound_accelerators": result["memory"]["memory_bound_accelerators"],
                "total_required_gb": result["memory"]["total_required_gb"],
            }
        )

    total_bytes = 0
    total_accelerators = 0
    for entry, result in zip(entries, results):
        weight = calculate_weight_memory(entry["model"], entry.get("precision", "BF16"))
        total_bytes += int(result["total_required_gb"] * 1_000_000_000)
        total_accelerators += int(result["memory_bound_accelerators"])

    return {
        "module": "llm-capacity-planner",
        "mode": "multi_model_upper_bound",
        "models": results,
        "total_required_gb": round(total_bytes / 1_000_000_000, 3),
        "accelerators_upper_bound": total_accelerators,
        "warnings": [
            "未实现权重/KV 共享、Prefix Cache 跨模型复用、动态调度与资源争抢模拟",
            "结果为各模型独占资源之和，适合做上界初估，不是生产最终配置",
            "多模型共卡或多模型调度需实机验证后校准",
        ],
    }
