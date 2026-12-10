"""数据治理与更新检查（Round 03）。

不抓取外部网页、不自动覆盖正式数据库；只检查本地数据质量与生成待审核变更。
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any

from .data import check_stale_records, load_records

COMMON_REQUIRED = {"source_url", "last_verified", "confidence", "status"}
KIND_SOURCE_FIELD = {
    "models": "source_url",
    "accelerators": "source_url",
    "hardware": "source_url",
    "engines": "source_url",
    "compatibility": "evidence_url",
}


def check_data_governance(
    root: str | Path,
    *,
    reference_date: date | None = None,
    max_days: int = 30,
) -> dict[str, Any]:
    root = Path(root)
    today = reference_date or datetime.now().astimezone().date()
    errors: list[str] = []
    warnings: list[str] = []
    counts: dict[str, int] = {}

    datasets = {
        "models": root / "models/model-catalog.yaml",
        "accelerators": root / "hardware/accelerator-catalog.yaml",
        "hardware": root / "hardware/hardware-catalog.yaml",
        "engines": root / "engines/engine-catalog.yaml",
        "compatibility": root / "compatibility/compatibility-matrix.yaml",
    }

    all_records: list[dict[str, Any]] = []
    for kind, path in datasets.items():
        if not path.exists():
            errors.append(f"missing {path}")
            continue
        records = load_records(path, kind)
        counts[kind] = len(records)
        all_records.extend(records)
        for index, record in enumerate(records):
            label = str(record.get("id") or record.get("model_id") or record.get("accelerator_id") or record.get("engine_id") or index)
            source_field = KIND_SOURCE_FIELD.get(kind, "source_url")
            required_fields = (COMMON_REQUIRED - {"source_url"}) | {source_field}
            for field in sorted(required_fields):
                if field not in record:
                    errors.append(f"{kind}.{label}: missing {field}")
            if not record.get(source_field):
                warnings.append(f"{kind}.{label}: {source_field} empty")
            if not record.get("last_verified"):
                warnings.append(f"{kind}.{label}: last_verified empty")
            if str(record.get("confidence", "D")).upper() == "D":
                warnings.append(f"{kind}.{label}: confidence=D")
            if str(record.get("status")) in {"unknown", "needs_verification", "needs_review", "unverified_official"}:
                warnings.append(f"{kind}.{label}: status={record.get('status')}")

    source_path = root / "sources/update_sources.yaml"
    source_path_v2 = root / "sources/update_sources_v2.yaml"
    sources: list[dict[str, Any]] = []
    for path in [source_path, source_path_v2]:
        if path.exists():
            sources.extend(load_records(path, "sources"))
    counts["sources"] = len(sources)

    stale = check_stale_records(all_records, reference_date=today, max_days=max_days)
    conflicts = [
        f"{record.get('id') or record.get('model_id') or record.get('accelerator_id') or record.get('engine_id')}: {record.get('notes')}"
        for record in all_records
        if any(keyword in str(record.get("notes", "")) for keyword in ["冲突", "待核实", "unverified", "conflict"])
    ]

    history_dir = root / "history"
    snapshot_count = len(list(history_dir.glob("*.yaml"))) + len(list(history_dir.glob("*.json"))) if history_dir.exists() else 0

    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "counts": counts,
        "stale_records": stale,
        "conflicts": conflicts,
        "source_tracking_required_fields": ["source_url", "source_date", "last_verified", "confidence", "status", "version"],
        "version_history": {
            "history_snapshot_count": snapshot_count,
            "note": "当前仓库无每周/每月自动数据更新；变更应通过 PR 审核，不得覆盖已审核生产数据",
        },
        "update_policy": {
            "weekly": "检查重要版本、发布公告、兼容性破坏性变更",
            "monthly": "全面更新模型、硬件、引擎、兼容矩阵和 Benchmark",
            "quarterly": "生态成熟度复核",
            "sources": "官方产品页、官方文档、GitHub Releases、官方适配矩阵、可复现 Benchmark",
        },
    }


def compare_records(before: list[dict[str, Any]], after: list[dict[str, Any]], key: str) -> dict[str, Any]:
    """生成新增/删除/修改变更报告；不写文件。"""
    old = {str(record.get(key)): record for record in before if record.get(key)}
    new = {str(record.get(key)): record for record in after if record.get(key)}
    added = sorted(set(new) - set(old))
    removed = sorted(set(old) - set(new))
    changed = []
    for record_id in sorted(set(old) & set(new)):
        diffs = {}
        fields = sorted(set(old[record_id]) | set(new[record_id]))
        for field in fields:
            if old[record_id].get(field) != new[record_id].get(field):
                diffs[field] = {"before": old[record_id].get(field), "after": new[record_id].get(field)}
        if diffs:
            changed.append({"id": record_id, "changes": diffs})
    return {"added": added, "removed": removed, "changed": changed}


def generate_update_report(before: list[dict[str, Any]], after: list[dict[str, Any]], key: str) -> str:
    diff = compare_records(before, after, key)
    lines = ["# Data Update Report", ""]
    lines.append(f"- Added: {len(diff['added'])}")
    lines.append(f"- Removed: {len(diff['removed'])}")
    lines.append(f"- Changed: {len(diff['changed'])}")
    lines.append("")
    if diff["added"]:
        lines.append("## Added")
        lines.extend(f"- {item}" for item in diff["added"])
        lines.append("")
    if diff["removed"]:
        lines.append("## Removed")
        lines.extend(f"- {item}" for item in diff["removed"])
        lines.append("")
    if diff["changed"]:
        lines.append("## Changed")
        for item in diff["changed"]:
            lines.append(f"- **{item['id']}**")
            for field, change in item["changes"].items():
                lines.append(f"  - {field}: `{change['before']}` → `{change['after']}`")
        lines.append("")
    lines.append("> 请人工审核来源与证据后再合并；不得未经验证直接覆盖正式数据库。")
    return "\n".join(lines)
