"""加速器候选筛选（V1.2）。

只做结构化筛选，不根据未核实规格给出性能结论。
CPU 底座与图形 GPU 不会默认进入大模型推理候选。
"""

from __future__ import annotations

from typing import Any

from .data import load_records

CPU_DEVICE_TYPES = {"cpu_host"}
GRAPHICS_PRIMARY = "graphics"


def select_accelerators(
    records: list[dict[str, Any]],
    *,
    workload: str | None = None,
    vendor: str | None = None,
    production_ready: bool = False,
    include_cpu_host: bool = False,
    include_graphics: bool = False,
) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for record in records:
        device_type = str(record.get("device_type", ""))
        primary = str(record.get("primary_workload", ""))
        if device_type in CPU_DEVICE_TYPES and not include_cpu_host:
            continue
        if primary == GRAPHICS_PRIMARY and not include_graphics:
            continue
        if workload and workload not in (record.get("supported_workloads") or []):
            continue
        if vendor and str(record.get("vendor", "")).lower() != vendor.lower():
            continue
        if production_ready and str(record.get("production_status", "")) != "shipping":
            continue
        candidates.append(record)
    return candidates


def rank_candidates(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """按证据强度排序：A/B 优先于 C/D；已交付优先于规划。"""
    rank = {"A": 4, "B": 3, "C": 2, "D": 1}
    production_rank = {"shipping": 4, "announced": 3, "planned": 2, "unknown": 1}
    return sorted(
        candidates,
        key=lambda r: (
            rank.get(str(r.get("confidence", "D")).upper(), 1),
            production_rank.get(str(r.get("production_status", "unknown")), 1),
        ),
        reverse=True,
    )


def select_from_catalog(
    catalog_path: str,
    *,
    workload: str | None = None,
    vendor: str | None = None,
    production_ready: bool = False,
) -> list[dict[str, Any]]:
    records = load_records(catalog_path, "accelerators")
    return rank_candidates(
        select_accelerators(
            records,
            workload=workload,
            vendor=vendor,
            production_ready=production_ready,
        )
    )
