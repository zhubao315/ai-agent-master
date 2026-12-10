"""模型/硬件/框架数据加载与校验。

数据纪律：
- 每条记录必须有 source_url / source_date / last_verified / confidence / status。
- confidence: A 官方规格或官方实测；B 可复现第三方实测；C 理论估算；D 未验证。
- status: verified / needs_verification / deprecated / unknown。
- 缺失字段只产生 warning；影响计算的关键字段在计算器内抛出明确错误。
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - 项目已有 PyYAML 依赖
    yaml = None  # type: ignore

CONFIDENCE_LEVELS = {"A", "B", "C", "D"}
STATUSES = {
    "verified",
    "verified_version_sensitive",
    "needs_verification",
    "needs_review",
    "partially_verified",
    "partially_verified_third_party",
    "unverified_official",
    "deprecated",
    "not_applicable",
    "unknown",
}

MODEL_REQUIRED = {
    "model_id",
    "vendor",
    "architecture",
    "total_parameters",
    "source_url",
    "source_date",
    "last_verified",
    "confidence",
    "status",
}
MODEL_STRUCTURE_FIELDS = {
    "num_hidden_layers",
    "num_attention_heads",
    "num_key_value_heads",
    "head_dim",
    "hidden_size",
    "max_position_embeddings",
}
HARDWARE_REQUIRED = {
    "accelerator_id",
    "vendor",
    "product_name",
    "product_form",
    "memory_capacity_gb",
    "source_url",
    "source_date",
    "last_verified",
    "confidence",
    "status",
}
FRAMEWORK_REQUIRED = {
    "framework_id",
    "vendor",
    "runtime",
    "model_support",
    "quantization_support",
    "source_url",
    "last_verified",
    "confidence",
    "status",
}
SOURCE_REQUIRED = {"id", "source_url", "last_verified", "confidence", "status"}
ACCELERATOR_REQUIRED = {
    "id",
    "vendor",
    "product_name",
    "device_type",
    "primary_workload",
    "source_url",
    "last_verified",
    "confidence",
    "status",
}
ENGINE_REQUIRED = {
    "engine_id",
    "name",
    "engine_type",
    "lifecycle_status",
    "source_url",
    "last_verified",
    "confidence",
    "status",
}
COMPAT_REQUIRED = {
    "accelerator_id",
    "engine_id",
    "status",
    "evidence_url",
    "tested_at",
    "last_verified",
    "confidence",
}
DEVICE_TYPES = {"accelerator", "board", "server", "supernode", "cpu_host", "edge_npu", "system"}
WORKLOADS = {
    "training",
    "inference",
    "training_inference",
    "general_gpu",
    "graphics",
    "edge_ai",
    "video_analytics",
    "scientific_compute",
    "cpu_host",
    "supernode",
}
COMPAT_STATUSES = {
    "official_supported",
    "vendor_supported",
    "community_supported",
    "experimental",
    "planned",
    "unsupported",
    "unknown",
}
ENGINE_LIFECYCLE = {"active", "maintenance", "archived", "unknown"}


class DataError(ValueError):
    """数据结构错误。"""


def load_yaml(path: str | Path) -> Any:
    if yaml is None:
        raise DataError("PyYAML 不可用：数据加载需要 yaml 模块")
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def load_records(path: str | Path, kind: str) -> list[dict[str, Any]]:
    data = load_yaml(path)
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        raise DataError(f"{path}: 顶层必须是含 records 列表的映射")
    records = data["records"]
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise DataError(f"{path}: records[{index}] 不是映射")
        record.setdefault("_kind", kind)
    return records


def index_by(records: list[dict[str, Any]], key: str) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for record in records:
        value = record.get(key)
        if value:
            result[str(value)] = record
    return result


def _check_common(record: dict[str, Any], required: set[str], label: str) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    missing = sorted(required - set(record))
    if missing:
        errors.append(f"{label}: 缺少必填字段 {', '.join(missing)}")
    confidence = str(record.get("confidence", "")).upper()
    if confidence not in CONFIDENCE_LEVELS:
        errors.append(f"{label}: confidence 必须是 A/B/C/D，实际 {confidence!r}")
        record["confidence"] = "D"
    status = str(record.get("status", ""))
    if status not in STATUSES:
        errors.append(f"{label}: status 非法 {status!r}")
        record["status"] = "unknown"
    source = str(record.get("source_url", "")).strip()
    if not source:
        warnings.append(f"{label}: source_url 为空，所有数值必须视为未验证")
    if confidence in {"A", "B"} and not source:
        errors.append(f"{label}: confidence={confidence} 但缺少 source_url")
    return errors, warnings


def validate_model(record: dict[str, Any], label: str = "model") -> tuple[list[str], list[str]]:
    errors, warnings = _check_common(record, MODEL_REQUIRED, label)
    parameters = record.get("total_parameters")
    if not isinstance(parameters, int) or parameters <= 0:
        errors.append(f"{label}: total_parameters 必须是正整数")
    model_type = str(record.get("model_type", "chat")).lower()
    if model_type not in {"chat", "embedding", "reranker", "multimodal", "speech", "video", "vision"}:
        warnings.append(f"{label}: model_type={model_type!r} 未识别，按未知模型类型处理")
    if model_type in {"embedding", "reranker", "speech", "video"}:
        warnings.append(f"{label}: {model_type} 不是生成式 LLM，不应套用 Decoder KV Cache 容量公式")
    architecture = str(record.get("architecture", "")).lower()
    if architecture not in {"dense", "moe"}:
        warnings.append(f"{label}: architecture={architecture!r} 非 dense/moe，需人工确认")
    if architecture == "moe":
        if not isinstance(record.get("expert_count"), int):
            warnings.append(f"{label}: MoE 缺少 expert_count")
        if not isinstance(record.get("experts_per_token"), int):
            warnings.append(f"{label}: MoE 缺少 experts_per_token")
    attention = str(record.get("attention_type", "standard")).lower()
    if attention in {"mla", "hybrid"} and not record.get("kv_cache_bytes_per_token"):
        warnings.append(f"{label}: {attention} 结构未提供 kv_cache_bytes_per_token，KV 计算将被拒绝")
    missing_structure = sorted(MODEL_STRUCTURE_FIELDS - set(record))
    if missing_structure:
        warnings.append(f"{label}: 缺少结构字段 {', '.join(missing_structure)}，KV 计算可能失败")
    return errors, warnings


def validate_hardware(record: dict[str, Any], label: str = "hardware") -> tuple[list[str], list[str]]:
    errors, warnings = _check_common(record, HARDWARE_REQUIRED, label)
    memory = record.get("memory_capacity_gb")
    if not isinstance(memory, (int, float)) or memory <= 0:
        errors.append(f"{label}: memory_capacity_gb 必须是正数")
    form = str(record.get("product_form", "")).lower()
    if form not in {"accelerator", "server", "supernode"}:
        warnings.append(f"{label}: product_form={form!r} 非 accelerator/server/supernode")
    for field in ("memory_bandwidth_tbps", "interconnect_bandwidth_gbps", "power_watts"):
        if field not in record:
            warnings.append(f"{label}: 缺少 {field}，网络/功耗规划不可用")
    return errors, warnings


def validate_framework(record: dict[str, Any], label: str = "framework") -> tuple[list[str], list[str]]:
    return _check_common(record, FRAMEWORK_REQUIRED, label)


def validate_source(record: dict[str, Any], label: str = "source") -> tuple[list[str], list[str]]:
    errors, warnings = _check_common(record, SOURCE_REQUIRED, label)
    if not record.get("claims"):
        warnings.append(f"{label}: claims 为空，无法判断该来源支持哪些结论")
    return errors, warnings


def validate_accelerator(record: dict[str, Any], label: str = "accelerator") -> tuple[list[str], list[str]]:
    errors, warnings = _check_common(record, ACCELERATOR_REQUIRED, label)
    device_type = str(record.get("device_type", ""))
    if device_type not in DEVICE_TYPES:
        errors.append(f"{label}: device_type 非法 {device_type!r}")
    primary = str(record.get("primary_workload", ""))
    if primary not in WORKLOADS:
        errors.append(f"{label}: primary_workload 非法 {primary!r}")
    supported = record.get("supported_workloads") or []
    if not isinstance(supported, list):
        errors.append(f"{label}: supported_workloads 必须是列表")
    elif primary not in supported:
        warnings.append(f"{label}: primary_workload 不在 supported_workloads 中")
    memory = record.get("memory_capacity_gb")
    if memory is not None and (not isinstance(memory, (int, float)) or memory <= 0):
        errors.append(f"{label}: memory_capacity_gb 必须为正数或 null")
    if str(record.get("confidence", "D")).upper() == "D" and str(record.get("status")) != "unknown":
        warnings.append(f"{label}: confidence=D 时 status 应为 unknown/needs_verification 类状态")
    return errors, warnings


def validate_engine(record: dict[str, Any], label: str = "engine") -> tuple[list[str], list[str]]:
    errors, warnings = _check_common(record, ENGINE_REQUIRED, label)
    lifecycle = str(record.get("lifecycle_status", ""))
    if lifecycle not in ENGINE_LIFECYCLE:
        errors.append(f"{label}: lifecycle_status 非法 {lifecycle!r}")
    if lifecycle == "archived" and str(record.get("status")) != "deprecated":
        warnings.append(f"{label}: lifecycle=archived 但 status 不是 deprecated")
    return errors, warnings


def validate_compatibility(record: dict[str, Any], label: str = "compat") -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    missing = sorted(COMPAT_REQUIRED - set(record))
    if missing:
        errors.append(f"{label}: 缺少必填字段 {', '.join(missing)}")
    status = str(record.get("status", ""))
    if status not in COMPAT_STATUSES:
        errors.append(f"{label}: status 非法 {status!r}")
        record["status"] = "unknown"
    confidence = str(record.get("confidence", "D")).upper()
    if confidence not in CONFIDENCE_LEVELS:
        errors.append(f"{label}: confidence 非法 {confidence!r}")
        record["confidence"] = "D"
    evidence = str(record.get("evidence_url", "")).strip()
    if not evidence:
        warnings.append(f"{label}: evidence_url 为空，兼容性结论不可追溯")
    if status in {"official_supported", "vendor_supported"} and not evidence:
        errors.append(f"{label}: status={status} 但缺少 evidence_url")
    return errors, warnings


def check_stale_records(records: list[dict[str, Any]], reference_date: date, max_days: int) -> list[str]:
    """返回超过 max_days 未核验的记录标签；缺失/不可解析的 last_verified 视为过期。"""
    stale: list[str] = []
    for record in records:
        label = str(
            record.get("id")
            or record.get("model_id")
            or record.get("accelerator_id")
            or record.get("engine_id")
            or "unknown"
        )
        raw = record.get("last_verified")
        try:
            verified = datetime.strptime(str(raw), "%Y-%m-%d").date()
        except (TypeError, ValueError):
            stale.append(f"{label}: last_verified 缺失或格式非法")
            continue
        if (reference_date - verified).days > max_days:
            stale.append(f"{label}: last_verified={verified}, 超过 {max_days} 天")
    return stale


def validate_ecosystem_data(root: str | Path) -> dict[str, Any]:
    """校验 V1.2 生态数据库：accelerators / engines / compatibility / benchmarks / sources_v2。"""
    root = Path(root)
    report: dict[str, Any] = {"errors": [], "warnings": [], "counts": {}}
    checks = [
        ("accelerators", root / "hardware" / "accelerator-catalog.yaml", validate_accelerator),
        ("engines", root / "engines" / "engine-catalog.yaml", validate_engine),
        ("compatibility", root / "compatibility" / "compatibility-matrix.yaml", validate_compatibility),
        ("sources_v2", root / "sources" / "update_sources_v2.yaml", validate_source),
    ]
    for kind, path, validator in checks:
        if not path.exists():
            report["errors"].append(f"missing {path}")
            continue
        records = load_records(path, kind)
        report["counts"][kind] = len(records)
        for index, record in enumerate(records):
            label = (
                f"{kind}[{index}]="
                f"{record.get('id') or record.get('engine_id') or record.get('accelerator_id') or ''}"
            )
            errors, warnings = validator(record, label)
            report["errors"].extend(errors)
            report["warnings"].extend(warnings)
    benchmark_path = root / "benchmarks" / "benchmark-catalog.yaml"
    if benchmark_path.exists():
        benchmark = load_yaml(benchmark_path) or {}
        records = benchmark.get("records") or []
        report["counts"]["benchmarks"] = len(records)
        if not records:
            report["warnings"].append("benchmarks: 无实测记录，所有性能结论必须标注理论估算")
    else:
        report["errors"].append(f"missing {benchmark_path}")
    return report


def validate_data_root(root: str | Path) -> dict[str, Any]:
    """校验 references/llm-capacity 下的 models/hardware/frameworks/sources 数据。"""
    root = Path(root)
    report: dict[str, Any] = {"errors": [], "warnings": [], "counts": {}}
    checks = [
        ("models", root / "models" / "model-catalog.yaml", validate_model),
        ("hardware", root / "hardware" / "hardware-catalog.yaml", validate_hardware),
        ("frameworks", root / "frameworks" / "compatibility-matrix.yaml", validate_framework),
        ("sources", root / "sources" / "update_sources.yaml", validate_source),
    ]
    for kind, path, validator in checks:
        if not path.exists():
            report["errors"].append(f"missing {path}")
            continue
        records = load_records(path, kind)
        report["counts"][kind] = len(records)
        for index, record in enumerate(records):
            errors, warnings = validator(record, f"{kind}[{index}]={record.get('model_id') or record.get('accelerator_id') or record.get('framework_id')}")
            report["errors"].extend(errors)
            report["warnings"].extend(warnings)
    return report
