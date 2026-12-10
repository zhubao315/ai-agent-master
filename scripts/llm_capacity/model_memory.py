"""模型权重显存计算：M_weights = P * B / 8。

规则：
- Dense 与 MoE 都使用 total_parameters；MoE 的 active_parameters 只影响计算量，不影响权重存储。
- 位数映射：FP32=32, BF16/FP16=16, FP8/INT8=8, INT4=4。
- 量化元数据开销默认 0；需要时由模型数据显式提供 overhead_ratio。
- 单位为十进制 GB（10^9 bytes）与二进制 GiB（2^30 bytes），两者同时输出，避免混淆。
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any

DECIMAL_GB = 1_000_000_000
BINARY_GIB = 1024 ** 3

BITS_PER_PARAMETER = {
    "FP32": 32,
    "BF16": 16,
    "FP16": 16,
    "FP8": 8,
    "INT8": 8,
    "INT4": 4,
}


class UnsupportedPrecision(ValueError):
    """模型没有给出该精度的可验证形状或权重字节数。"""


@dataclass
class WeightMemoryResult:
    model_id: str
    architecture: str
    precision: str
    total_parameters: int
    active_parameters: int | None
    bits_per_parameter: float
    weight_bytes: int
    overhead_bytes: int
    total_bytes: int
    total_gb: float
    total_gib: float
    formula: str
    confidence: str
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "model_id": self.model_id,
            "architecture": self.architecture,
            "precision": self.precision,
            "total_parameters": self.total_parameters,
            "active_parameters": self.active_parameters,
            "bits_per_parameter": self.bits_per_parameter,
            "weight_bytes": self.weight_bytes,
            "overhead_bytes": self.overhead_bytes,
            "total_bytes": self.total_bytes,
            "total_gb": round(self.total_gb, 3),
            "total_gib": round(self.total_gib, 3),
            "formula": self.formula,
            "confidence": self.confidence,
            "notes": self.notes,
        }


def _model_confidence(model: dict[str, Any]) -> str:
    value = str(model.get("confidence", "D")).upper()
    return value if value in {"A", "B", "C", "D"} else "D"


def calculate_weight_memory(
    model: dict[str, Any],
    precision: str = "BF16",
    *,
    overhead_ratio: float | None = None,
    total_bytes_override: int | None = None,
) -> WeightMemoryResult:
    """按总参数量计算权重存储下限；不计算运行时/KV/通信开销。"""
    model_id = str(model.get("model_id", "unknown"))
    architecture = str(model.get("architecture", "unknown"))
    precision = precision.upper()
    notes: list[str] = []
    total_parameters = model.get("total_parameters")

    overrides = model.get("weight_bytes_by_precision") or {}
    if total_bytes_override is not None:
        weight_bytes = int(total_bytes_override)
        notes.append("使用调用方提供的 total_bytes_override，未按参数公式复算")
        bits: float = 0.0
    elif precision in overrides:
        weight_bytes = int(overrides[precision])
        bits = BITS_PER_PARAMETER.get(precision, 0.0)
        notes.append(f"使用模型数据中的 {precision} 实测权重字节数")
    else:
        total_parameters = model.get("total_parameters")
        if not isinstance(total_parameters, int) or total_parameters <= 0:
            raise UnsupportedPrecision(f"{model_id}: total_parameters 缺失或无效，无法按参数公式计算权重")
        bits = BITS_PER_PARAMETER.get(precision, 0.0)
        if not bits:
            raise UnsupportedPrecision(
                f"{model_id}: 未登记 {precision} 的位数，也未给出 weight_bytes_by_precision.{precision}"
            )
        weight_bytes = math.ceil(total_parameters * bits / 8)

    overhead_bytes = 0
    if overhead_ratio is not None:
        overhead_bytes = round(weight_bytes * overhead_ratio)
        notes.append(f"使用调用方 overhead_ratio={overhead_ratio} 计算额外开销")
    else:
        ratio = model.get("quantization_metadata_overhead_ratio")
        if ratio is not None:
            overhead_bytes = round(weight_bytes * float(ratio))
            notes.append(f"使用模型数据中的 quantization_metadata_overhead_ratio={ratio}")
        else:
            metadata = (model.get("quantization_metadata") or {}).get(precision)
            if metadata:
                group_size = int(metadata.get("group_size", 1))
                scale = int(metadata.get("scale_bytes_per_group", 0))
                zero_point = int(metadata.get("zero_point_bytes_per_group", 0))
                alignment = int(metadata.get("alignment_bytes", 0))
                groups = math.ceil(total_parameters / group_size) if total_parameters else 0
                overhead_bytes = groups * (scale + zero_point) + alignment
                notes.append(
                    f"计入量化元数据估算：{groups} groups × ({scale}+{zero_point}) bytes + {alignment} bytes"
                )
                if str(metadata.get("status", "estimated")) == "estimated":
                    notes.append("量化元数据为 estimated，不是实测值")
            elif precision in {"FP8", "INT8", "INT4", "AWQ", "GPTQ", "GGUF_Q4_K_XL", "GGUF_IQ4_XS"}:
                notes.append("未登记量化元数据开销：结果不含 scale/zero-point/对齐，不得作为最终部署显存")
    total_bytes = weight_bytes + overhead_bytes

    if architecture.lower() == "moe":
        notes.append("MoE：权重规模按 total_parameters 计算；active_parameters 仅用于每 Token 计算量估算")
    notes.append("结果为权重存储下限，不含激活、运行时工作区、通信缓冲与 KV Cache")

    formula = (
        "total_bytes_override"
        if total_bytes_override is not None
        else f"ceil(total_parameters * {bits:g} / 8) + metadata"
    )
    return WeightMemoryResult(
        model_id=model_id,
        architecture=architecture,
        precision=precision,
        total_parameters=total_parameters,
        active_parameters=model.get("active_parameters"),
        bits_per_parameter=bits,
        weight_bytes=weight_bytes,
        overhead_bytes=overhead_bytes,
        total_bytes=total_bytes,
        total_gb=total_bytes / DECIMAL_GB,
        total_gib=total_bytes / BINARY_GIB,
        formula=formula,
        confidence=_model_confidence(model),
        notes=notes,
    )
