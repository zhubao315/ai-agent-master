#!/usr/bin/env python3
"""离线 Agent 评测评分器：从结构化结果计算指标，无网络、不执行模型调用。

用法：
  python3 evals/runner.py --results <results.json> [--baseline <baseline.json>]
  python3 evals/runner.py --self-test        # 仅验证评分逻辑，使用合成数据

结果状态：PASS / FAIL / BLOCKED / NOT_TESTED / NOT_APPLICABLE
合成数据不得作为真实评测结果。
"""
import argparse
import json
import sys

STATES = ("PASS", "FAIL", "BLOCKED", "NOT_TESTED", "NOT_APPLICABLE")


def load(path):
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    return doc.get("results", []) if isinstance(doc, dict) else doc


def percentile(values, q):
    if not values:
        return None
    ordered = sorted(values)
    k = (len(ordered) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(ordered) - 1)
    return round(ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo), 3)


def compute(results):
    usable = [r for r in results if r.get("status") == "PASS"]
    n = len(usable)
    def rate(key, truthy):
        vals = [r.get("metrics", {}).get(key) for r in usable]
        vals = [v for v in vals if v is not None]
        if not vals:
            return "NOT_TESTED"
        return round(sum(1 for v in vals if bool(v) == truthy) / len(vals), 3)
    durations = [r.get("metrics", {}).get("completion_time_seconds") for r in usable]
    durations = [d for d in durations if isinstance(d, (int, float))]
    tokens = [r.get("metrics", {}).get("tokens_total") for r in usable]
    tokens = [t for t in tokens if isinstance(t, (int, float))]
    price = next((r.get("metrics", {}).get("unit_price") for r in usable
                  if isinstance(r.get("metrics", {}).get("unit_price"), (int, float))), None)
    status_counts = {s: sum(1 for r in results if r.get("status") == s) for s in STATES}
    blocked = status_counts["BLOCKED"]
    overall = "PASS"
    if status_counts["FAIL"]:
        overall = "FAIL"
    elif blocked:
        overall = "BLOCKED"
    elif n == 0:
        overall = "NOT_TESTED"
    return {
        "sample_size": n,
        "status_counts": status_counts,
        "metrics": {
            "task_success_rate": rate("task_success", True),
            "tool_call_success_rate": rate("tool_call_success", True),
            "hallucination_rate": rate("hallucination", True),
            "human_intervention_rate": rate("human_intervention", True),
            "completion_time_p50_seconds": percentile(durations, 0.5),
            "completion_time_p95_seconds": percentile(durations, 0.95),
            "token_cost": round(sum(tokens) * price, 4) if tokens and price is not None else "PENDING",
        },
        "overall": overall,
        "note": "No real invocation evidence; results are only as trustworthy as their source records.",
    }


def compare(current, baseline):
    out = {}
    for key, value in current["metrics"].items():
        old = baseline["metrics"].get(key)
        if isinstance(value, (int, float)) and isinstance(old, (int, float)):
            out[key] = {"current": value, "baseline": old, "delta": round(value - old, 4)}
        else:
            out[key] = {"current": value, "baseline": old, "delta": "NOT_COMPARABLE"}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", help="structured results JSON")
    ap.add_argument("--baseline", help="baseline results JSON for version comparison")
    ap.add_argument("--self-test", action="store_true", help="synthetic fixture; validates scoring logic only")
    a = ap.parse_args()
    if not a.self_test and not a.results:
        print("FAIL: --results required (or use --self-test)", file=sys.stderr)
        return 1
    if a.self_test:
        synthetic = [
            {"case_id": "SYN-001", "status": "PASS", "metrics": {
                "task_success": True, "tool_call_success": True, "hallucination": False,
                "human_intervention": False, "completion_time_seconds": 12.5, "tokens_total": 1000}},
            {"case_id": "SYN-002", "status": "PASS", "metrics": {
                "task_success": False, "tool_call_success": True, "hallucination": True,
                "human_intervention": True, "completion_time_seconds": 30.0, "tokens_total": 2000}},
            {"case_id": "SYN-003", "status": "BLOCKED", "metrics": {}},
        ]
        result = compute(synthetic)
        result["note"] = "SYNTHETIC FIXTURE - validates scoring logic only, NOT a real evaluation"
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    current = compute(load(a.results))
    if a.baseline:
        current["version_comparison"] = compare(current, load(a.baseline))
    print(json.dumps(current, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
