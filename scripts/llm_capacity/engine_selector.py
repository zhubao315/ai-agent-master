"""推理引擎智能选型（V1.2）。

硬门槛优先：
1. 兼容性状态必须为 official_supported / vendor_supported / community_supported；
2. 引擎生命周期不得为 archived / unknown；
3. 量化格式必须在引擎支持列表内（或引擎声明 "*"）。

不满足硬门槛的引擎直接淘汰，不允许用性能/成本分数补偿。
没有实测 Benchmark 时性能取中性分并明确警告。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .data import index_by, load_records

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_ROOT = REPO_ROOT / "references" / "llm-capacity"

ALLOWED_COMPAT = {"official_supported", "vendor_supported", "community_supported"}
COMPAT_SCORE = {"official_supported": 5, "vendor_supported": 4, "community_supported": 3}
LIFECYCLE_SCORE = {"active": 5, "maintenance": 2, "archived": 0, "unknown": 1}

WORKLOAD_HINTS: dict[str, list[str]] = {
    "general_api": ["vllm", "sglang"],
    "high_concurrency": ["vllm", "tensorrt-llm"],
    "rag": ["vllm", "sglang"],
    "agent": ["sglang", "sglang-ascend"],
    "multi_turn": ["sglang", "sglang-ascend"],
    "shared_prefix": ["sglang", "sglang-ascend"],
    "nvidia_high_throughput": ["tensorrt-llm", "vllm"],
    "low_latency": ["tensorrt-llm", "vllm"],
    "ascend_production": ["mindie", "vllm-ascend"],
    "ascend_vllm_compat": ["vllm-ascend", "mindie"],
    "ascend_agent": ["sglang-ascend", "mindie"],
    "ascend_pd": ["mindie", "sglang-ascend"],
    "domestic_models": ["lmdeploy", "vllm"],
    "cambricon_native": ["magicmind"],
    "sophgo_native": ["sophon-sdk"],
    "moore_threads_native": ["musa"],
    "metax_native": ["mxmaca"],
    "hygon_native": ["hygon-runtime"],
    "local_prototype": ["ollama", "llama-cpp"],
    "development": ["ollama", "llama-cpp"],
    "offline": ["llama-cpp", "ollama"],
    "edge": ["llama-cpp", "mlc-llm", "mlx-lm"],
    "cpu": ["llama-cpp"],
    "mac_local": ["mlx-lm", "llama-cpp"],
    "mobile": ["mlc-llm"],
    "multi_model_service": ["triton-inference-server", "xinference"],
    "model_management": ["xinference", "ollama"],
}


def _load_all(root: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    engines = load_records(root / "engines" / "engine-catalog.yaml", "engines")
    compat = load_records(root / "compatibility" / "compatibility-matrix.yaml", "compatibility")
    benchmarks = load_records(root / "benchmarks" / "benchmark-catalog.yaml", "benchmarks")
    return engines, compat, benchmarks


def _quantization_ok(engine: dict[str, Any], quantization: str) -> tuple[bool, str]:
    support = engine.get("quantization_support")
    if support is None or (isinstance(support, str) and not support.strip()):
        return True, "引擎未声明量化支持范围，按待核实处理"
    if isinstance(support, str):
        support = [part.strip() for part in support.replace(",", " ").split()]
    if "*" in support or quantization in support:
        return True, ""
    return False, f"不支持量化 {quantization}；声明支持 {support}"


def select_engine(
    *,
    model: dict[str, Any],
    accelerator_id: str,
    workload_type: str = "general_api",
    quantization: str = "BF16",
    input_tokens: int | None = None,
    output_tokens: int | None = None,
    latency_sla: str | None = None,
    root: Path | str = DEFAULT_DATA_ROOT,
) -> dict[str, Any]:
    """返回推荐引擎、备选、淘汰原因和警告；无候选时 recommended=None。"""
    root = Path(root)
    engines, compat, benchmarks = _load_all(root)
    engine_index = index_by(engines, "engine_id")

    rows = [row for row in compat if str(row.get("accelerator_id")) == accelerator_id]
    if not rows:
        return {
            "recommended": None,
            "alternatives": [],
            "rejected": [],
            "warnings": [f"兼容矩阵中没有 {accelerator_id} 的记录，按 unknown 硬门槛淘汰全部引擎"],
            "hardgate": "compatibility_unknown",
        }

    benchmark_by_engine = {str(row.get("engine")) for row in benchmarks}
    hints = set(WORKLOAD_HINTS.get(workload_type, []))
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    warnings: list[str] = []

    for row in rows:
        engine_id = str(row.get("engine_id"))
        engine = engine_index.get(engine_id)
        if engine is None:
            rejected.append({"engine_id": engine_id, "reason": "引擎目录中不存在"})
            continue

        status = str(row.get("status", "unknown"))
        if status not in ALLOWED_COMPAT:
            rejected.append({"engine_id": engine_id, "reason": f"兼容性状态 {status} 未通过硬门槛"})
            continue

        lifecycle = str(engine.get("lifecycle_status", "unknown"))
        if lifecycle in {"archived", "unknown"}:
            rejected.append({"engine_id": engine_id, "reason": f"生命周期 {lifecycle} 不适合新项目"})
            continue

        ok, reason = _quantization_ok(engine, quantization)
        if not ok:
            rejected.append({"engine_id": engine_id, "reason": reason})
            continue
        if reason:
            warnings.append(f"{engine_id}: {reason}")

        attention = str(model.get("attention_type", "standard")).lower()
        if attention in {"mla", "hybrid", "ced_sparse", "sliding_window"}:
            warnings.append(
                f"{engine_id}: 模型注意力结构为 {attention}，需在目标引擎版本上验证算子支持，不能按 Dense 模型假设"
            )

        compat_score = COMPAT_SCORE.get(status, 0)
        perf_score = 4 if engine_id in benchmark_by_engine else 2
        if engine_id not in benchmark_by_engine:
            warnings.append(f"{engine_id}: 无可复现实测 Benchmark，性能取中性分")
        reliability = LIFECYCLE_SCORE.get(lifecycle, 1)
        maintainability = 5 if engine.get("openai_api") in {True, "partial"} else 3
        cost = 3  # 无价格输入，中性
        hint_bonus = 1 if engine_id in hints else 0

        score = (
            0.30 * compat_score
            + 0.20 * perf_score
            + 0.20 * reliability
            + 0.15 * maintainability
            + 0.15 * cost
            + hint_bonus
        )

        accepted.append(
            {
                "engine_id": engine_id,
                "name": engine.get("name"),
                "engine_type": engine.get("engine_type"),
                "compatibility_status": status,
                "lifecycle_status": lifecycle,
                "runtime_version": row.get("runtime_version"),
                "quantization": quantization,
                "parallel_mode": row.get("parallel_mode"),
                "score": round(score, 3),
                "score_breakdown": {
                    "compatibility": compat_score,
                    "performance": perf_score,
                    "reliability": reliability,
                    "maintainability": maintainability,
                    "cost": cost,
                    "workload_hint_bonus": hint_bonus,
                },
                "evidence_url": row.get("evidence_url"),
                "notes": row.get("notes") or engine.get("notes") or "",
            }
        )

    accepted.sort(key=lambda item: item["score"], reverse=True)
    if not accepted:
        return {
            "recommended": None,
            "alternatives": [],
            "rejected": rejected,
            "warnings": warnings,
            "hardgate": "all_rejected",
        }

    top = accepted[0]
    return {
        "recommended": top,
        "alternatives": accepted[1:],
        "rejected": rejected,
        "warnings": warnings,
        "workload_type": workload_type,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_sla": latency_sla,
        "hardgate": "passed",
        "scoring_weights": {"compatibility": 0.30, "performance": 0.20, "reliability": 0.20, "maintainability": 0.15, "cost": 0.15},
        "note": "兼容性硬门槛通过后按加权评分排序；无实测 Benchmark 的性能分为中性值，不代表 SLA。",
    }
