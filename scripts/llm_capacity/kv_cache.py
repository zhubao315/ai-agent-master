"""KV Cache 显存计算。

标准 Transformer（非 MLA）:
  bytes_per_token = 2 * L * H_kv * D_h * dtype_bytes
  M_KV = bytes_per_token * unique_tokens

GQA/MQA 通过 num_key_value_heads 体现（MQA 通常为 1）。
MLA、混合注意力、滑动窗口等结构不能套用普通公式：
- 有 kv_cache_bytes_per_token 时用模型数据给出的实测/官方值；
- 没有则拒绝计算，避免编造。

prefix_tokens 表示多个请求共享的前缀长度，用于 Prefix Cache 粗算；
它只减少唯一 Token 数，不代表所有框架都能复用该前缀。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .model_memory import DECIMAL_GB, BINARY_GIB


class UnsupportedAttention(ValueError):
    """注意力结构没有可验证的 KV 计算适配器。"""


DTYPE_BYTES = {
    "FP32": 4,
    "BF16": 2,
    "FP16": 2,
    "FP8": 1,
    "INT8": 1,
}


@dataclass
class KVCacheResult:
    model_id: str
    attention_type: str
    dtype: str
    input_tokens: int
    output_tokens: int
    concurrent_requests: int
    prefix_tokens: int
    effective_tokens_per_request: int
    unique_tokens: int
    bytes_per_token: int
    total_bytes: int
    total_gb: float
    total_gib: float
    formula: str
    confidence: str
    notes: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "model_id": self.model_id,
            "attention_type": self.attention_type,
            "dtype": self.dtype,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "concurrent_requests": self.concurrent_requests,
            "prefix_tokens": self.prefix_tokens,
            "effective_tokens_per_request": self.effective_tokens_per_request,
            "unique_tokens": self.unique_tokens,
            "bytes_per_token": self.bytes_per_token,
            "total_bytes": self.total_bytes,
            "total_gb": round(self.total_gb, 3),
            "total_gib": round(self.total_gib, 3),
            "formula": self.formula,
            "confidence": self.confidence,
            "notes": self.notes,
            "warnings": self.warnings,
        }


def _model_confidence(model: dict[str, Any]) -> str:
    value = str(model.get("confidence", "D")).upper()
    return value if value in {"A", "B", "C", "D"} else "D"


def _head_dim(model: dict[str, Any]) -> int:
    explicit = model.get("head_dim")
    if isinstance(explicit, int) and explicit > 0:
        return explicit
    hidden = model.get("hidden_size")
    heads = model.get("num_attention_heads")
    if isinstance(hidden, int) and isinstance(heads, int) and heads > 0:
        return hidden // heads
    raise UnsupportedAttention(
        f"{model.get('model_id', 'unknown')}: head_dim 缺失，且无法由 hidden_size/num_attention_heads 推导"
    )


def calculate_kv_cache(
    model: dict[str, Any],
    *,
    input_tokens: int,
    output_tokens: int,
    concurrent_requests: int,
    dtype: str = "BF16",
    prefix_tokens: int = 0,
    window_size: int | None = None,
) -> KVCacheResult:
    """计算目标并发下 KV Cache 的理论下限。"""
    model_id = str(model.get("model_id", "unknown"))
    attention_type = str(model.get("attention_type", "standard")).lower()
    dtype = dtype.upper()
    notes: list[str] = []
    warnings: list[str] = []

    if input_tokens < 0 or output_tokens < 0 or concurrent_requests <= 0:
        raise ValueError("input_tokens/output_tokens 必须非负，concurrent_requests 必须为正")
    if dtype not in DTYPE_BYTES:
        raise ValueError(f"不支持的 dtype: {dtype}；可选 {sorted(DTYPE_BYTES)}")

    tokens_per_request = input_tokens + output_tokens
    if window_size:
        tokens_per_request = min(tokens_per_request, int(window_size))
        notes.append(f"应用滑动窗口 {window_size}，每请求有效 Token 截断为 {tokens_per_request}")

    prefix = min(max(int(prefix_tokens), 0), tokens_per_request)
    if prefix:
        unique_tokens = prefix + concurrent_requests * (tokens_per_request - prefix)
        notes.append(f"Prefix Cache 共享 {prefix} Token：唯一 Token 数按前缀 + 各请求增量计算")
    else:
        unique_tokens = tokens_per_request * concurrent_requests

    explicit_raw = model.get("kv_cache_bytes_per_token")
    explicit_per_token = None
    if isinstance(explicit_raw, dict):
        explicit_per_token = explicit_raw.get(dtype, explicit_raw.get("default"))
    else:
        explicit_per_token = explicit_raw

    if attention_type in {"mla", "hybrid", "sliding_window"} or explicit_per_token:
        if not explicit_per_token:
            raise UnsupportedAttention(
                f"{model_id}: attention_type={attention_type} 必须提供 kv_cache_bytes_per_token[{dtype}]，拒绝套用普通公式"
            )
        if isinstance(explicit_per_token, str) and explicit_per_token.startswith("measured:"):
            warnings.append("kv_cache_bytes_per_token 来自第三方实测，需复核测试条件")
            explicit_per_token = explicit_per_token.split(":", 1)[1]
        bytes_per_token = int(explicit_per_token)
        formula = "kv_cache_bytes_per_token[dtype] * unique_tokens"
        notes.append("使用模型数据中的每 Token KV 字节数，不套用标准 Transformer 公式")
        confidence = _model_confidence(model)
    else:
        layers = model.get("num_hidden_layers")
        kv_heads = model.get("num_key_value_heads")
        if not isinstance(layers, int) or layers <= 0 or not isinstance(kv_heads, int) or kv_heads <= 0:
            raise UnsupportedAttention(
                f"{model_id}: num_hidden_layers / num_key_value_heads 缺失或无效"
            )
        head_dim = _head_dim(model)
        bytes_per_token = 2 * layers * kv_heads * head_dim * DTYPE_BYTES[dtype]
        formula = "2 * L * H_kv * D_h * dtype_bytes * unique_tokens"
        confidence = "C"
        if attention_type == "mqa":
            notes.append("MQA：num_key_value_heads 通常为 1")
        elif attention_type in {"gqa", "standard"} and kv_heads != model.get("num_attention_heads"):
            notes.append("GQA：按 num_key_value_heads 而非 num_attention_heads 计算")
        warnings.append("理论下限，未包含 Block 表、对齐、预留与框架实际内存管理开销")

    total_bytes = bytes_per_token * unique_tokens

    return KVCacheResult(
        model_id=model_id,
        attention_type=attention_type,
        dtype=dtype,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        concurrent_requests=concurrent_requests,
        prefix_tokens=prefix,
        effective_tokens_per_request=tokens_per_request,
        unique_tokens=unique_tokens,
        bytes_per_token=bytes_per_token,
        total_bytes=total_bytes,
        total_gb=total_bytes / DECIMAL_GB,
        total_gib=total_bytes / BINARY_GIB,
        formula=formula,
        confidence=confidence,
        notes=notes,
        warnings=warnings,
    )
