#!/usr/bin/env python3
"""离线评测评分器单元测试（仅合成数据，不验证任何业务能力）。"""
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUNNER = os.path.join(ROOT, "evals", "runner.py")
spec = importlib.util.spec_from_file_location("runner", RUNNER)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def main():
    checks = []
    empty = runner.compute([])
    checks.append(("empty -> NOT_TESTED", empty["overall"] == "NOT_TESTED"
                   and empty["metrics"]["task_success_rate"] == "NOT_TESTED"))
    blocked = runner.compute([{"case_id": "S1", "status": "BLOCKED", "metrics": {}}])
    checks.append(("blocked -> BLOCKED", blocked["overall"] == "BLOCKED"))
    failed = runner.compute([{"case_id": "S2", "status": "FAIL", "metrics": {}}])
    checks.append(("fail -> FAIL", failed["overall"] == "FAIL"))
    data = [
        {"case_id": "S3", "status": "PASS", "metrics": {
            "task_success": True, "tool_call_success": True, "hallucination": False,
            "human_intervention": False, "completion_time_seconds": 10, "tokens_total": 100}},
        {"case_id": "S4", "status": "PASS", "metrics": {
            "task_success": False, "tool_call_success": False, "hallucination": True,
            "human_intervention": True, "completion_time_seconds": 20, "tokens_total": 300}},
    ]
    got = runner.compute(data)
    checks.append(("task rate 0.5", got["metrics"]["task_success_rate"] == 0.5))
    checks.append(("tool rate 0.5", got["metrics"]["tool_call_success_rate"] == 0.5))
    checks.append(("hallucination 0.5", got["metrics"]["hallucination_rate"] == 0.5))
    checks.append(("p95 percentile", got["metrics"]["completion_time_p95_seconds"] == 19.5))
    checks.append(("cost PENDING without price", got["metrics"]["token_cost"] == "PENDING"))
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
