"""LLM Capacity Engineering 确定性计算内核。

仅使用 Python 标准库；YAML 只在数据加载/CLI 层用到（项目已有 PyYAML 依赖）。
所有计算器对缺失数据返回明确错误或 None + warning，不生成臆测数值。
"""

__version__ = "2.1.0"

from .model_memory import calculate_weight_memory, WeightMemoryResult, UnsupportedPrecision
from .kv_cache import calculate_kv_cache, KVCacheResult, UnsupportedAttention
from .concurrency import calculate_concurrency, calculate_mixed_workload, ConcurrencyResult
from .requirement_validator import validate_request
from .production_planner import (
    build_production_assessment,
    calculate_cost,
    domestic_comparison,
    plan_enterprise_multi_model,
    plan_test_and_production,
)
from .data_governance import check_data_governance, compare_records, generate_update_report
from .engine_selector import select_engine
from .accelerator_selector import select_accelerators, rank_candidates

__all__ = [
    "calculate_weight_memory",
    "WeightMemoryResult",
    "UnsupportedPrecision",
    "calculate_kv_cache",
    "KVCacheResult",
    "UnsupportedAttention",
    "calculate_concurrency",
    "ConcurrencyResult",
    "calculate_mixed_workload",
    "validate_request",
    "build_production_assessment",
    "calculate_cost",
    "domestic_comparison",
    "plan_enterprise_multi_model",
    "plan_test_and_production",
    "check_data_governance",
    "compare_records",
    "generate_update_report",
    "select_engine",
    "select_accelerators",
    "rank_candidates",
]
