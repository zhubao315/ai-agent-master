"""并发口径换算。

核心原则：
- 在线用户数 != 请求到达率 != 同时在途请求数 != 同时生成请求数。
- 使用 Little's Law: C = lambda * W。
- 当调用方直接给出 active_requests_override 时优先使用，避免把在线用户误当并发请求。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ConcurrencyResult:
    online_users: int
    requests_per_minute_per_user: float
    model_share: float
    calls_per_request: float
    retry_rate: float
    avg_latency_s: float | None
    request_rate_qps: float
    model_request_rate_qps: float
    active_requests: float | None
    input_token_rate: float | None
    output_token_rate: float | None
    formula: str
    warnings: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "online_users": self.online_users,
            "requests_per_minute_per_user": self.requests_per_minute_per_user,
            "model_share": self.model_share,
            "calls_per_request": self.calls_per_request,
            "retry_rate": self.retry_rate,
            "avg_latency_s": self.avg_latency_s,
            "request_rate_qps": round(self.request_rate_qps, 4),
            "model_request_rate_qps": round(self.model_request_rate_qps, 4),
            "active_requests": None if self.active_requests is None else round(self.active_requests, 2),
            "input_token_rate": None if self.input_token_rate is None else round(self.input_token_rate, 2),
            "output_token_rate": None if self.output_token_rate is None else round(self.output_token_rate, 2),
            "formula": self.formula,
            "warnings": self.warnings,
        }


def calculate_concurrency(
    *,
    online_users: int,
    requests_per_minute_per_user: float,
    model_share: float = 1.0,
    calls_per_request: float = 1.0,
    retry_rate: float = 0.0,
    avg_latency_s: float | None = None,
    avg_input_tokens: int | None = None,
    avg_output_tokens: int | None = None,
    active_requests_override: float | None = None,
) -> ConcurrencyResult:
    """从在线用户推算 QPS、活跃请求与 Token 速率。"""
    if online_users < 0 or requests_per_minute_per_user < 0:
        raise ValueError("online_users 与 requests_per_minute_per_user 必须非负")
    for name, value in (("model_share", model_share), ("calls_per_request", calls_per_request), ("retry_rate", retry_rate)):
        if not 0 <= value <= 100:
            raise ValueError(f"{name} 超出合理范围 0..100")

    warnings: list[str] = []
    request_rate_qps = online_users * requests_per_minute_per_user / 60.0
    model_qps = request_rate_qps * model_share * calls_per_request * (1.0 + retry_rate)

    if active_requests_override is not None:
        active = float(active_requests_override)
        warnings.append("使用调用方给出的 active_requests_override，未用 Little's Law 反推")
    elif avg_latency_s is not None:
        active = model_qps * avg_latency_s
    else:
        active = None
        warnings.append("缺少 avg_latency_s 且未给 active_requests_override，无法计算在途请求数")

    if active is not None:
        warnings.append("在途请求数包含排队/等待请求，不等于同时执行 Decode 的请求数")

    input_tps = None
    output_tps = None
    if avg_input_tokens is not None:
        input_tps = model_qps * avg_input_tokens
    else:
        warnings.append("缺少 avg_input_tokens，无法计算输入 Token/s")
    if avg_output_tokens is not None:
        output_tps = model_qps * avg_output_tokens
    else:
        warnings.append("缺少 avg_output_tokens，无法计算输出 Token/s")

    return ConcurrencyResult(
        online_users=online_users,
        requests_per_minute_per_user=requests_per_minute_per_user,
        model_share=model_share,
        calls_per_request=calls_per_request,
        retry_rate=retry_rate,
        avg_latency_s=avg_latency_s,
        request_rate_qps=request_rate_qps,
        model_request_rate_qps=model_qps,
        active_requests=active,
        input_token_rate=input_tps,
        output_token_rate=output_tps,
        formula="lambda = users * rpm / 60; Q_model = lambda * share * calls * (1+retry); C = Q_model * W",
        warnings=warnings,
    )


def calculate_mixed_workload(
    entries: list[dict[str, Any]],
    *,
    concurrency: int,
) -> dict[str, Any]:
    """混合负载加权：按请求占比折算平均输入输出与 Token 速率。

    仅做请求级加权，不模拟调度、排队、Prefix Cache 或优先级。
    """
    if concurrency <= 0:
        raise ValueError("concurrency 必须为正")
    if not entries:
        raise ValueError("entries 不能为空")
    total_share = sum(float(entry.get("share", 0)) for entry in entries)
    if abs(total_share - 1.0) > 1e-6:
        raise ValueError(f"请求占比之和必须为 1，实际 {total_share}")

    avg_input = 0.0
    avg_output = 0.0
    rows: list[dict[str, Any]] = []
    for entry in entries:
        share = float(entry.get("share", 0))
        input_tokens = int(entry.get("input_tokens", 0))
        output_tokens = int(entry.get("output_tokens", 0))
        avg_input += share * input_tokens
        avg_output += share * output_tokens
        rows.append(
            {
                "name": entry.get("name", "unknown"),
                "share": share,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "active_requests": round(share * concurrency, 2),
            }
        )

    return {
        "concurrency": concurrency,
        "entries": rows,
        "avg_input_tokens": round(avg_input, 2),
        "avg_output_tokens": round(avg_output, 2),
        "input_token_rate": round(concurrency * avg_input, 2),
        "output_token_rate": round(concurrency * avg_output, 2),
        "warnings": [
            "请求占比加权不代表真实调度结果；短请求通常优先完成，长请求会拉高 P95/P99",
            "未模拟 Prefix Cache、Radix Cache 或 Agent 多轮共享前缀",
            "混合负载的并发连接数不等于活跃 Decode 请求数",
        ],
    }
