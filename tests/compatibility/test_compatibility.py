#!/usr/bin/env python3
"""兼容性测试：静态矩阵一致性 + 现场证据可用性（不联网、不伪造运行时结论）。"""
import json
import os
import sys

try:
    import yaml
except ImportError:
    yaml = None

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATE = os.environ.get("AI_AGENT_INSTALLED_STATE", "/data/ai-agent-next/installed-state.json")


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as handle:
        return yaml.safe_load(handle) if yaml else None


def main():
    if yaml is None:
        print("compatibility: BLOCKED - PyYAML unavailable")
        return 0
    man = load("manifest.yaml")
    dist = load("dist/manifest.yaml")
    problems = []
    version = str(man.get("skill_version"))
    matrix = man.get("compatibility_matrix") or []
    if not any(row.get("skill_version") == version for row in matrix):
        problems.append("current skill_version missing from compatibility_matrix")
    if any(row.get("status") == "VERIFIED" and not row.get("evidence") for row in matrix):
        problems.append("VERIFIED matrix row without evidence")
    if (man.get("compatibility") or {}).get("verified_version") != \
       (dist.get("compatibility") or {}).get("verified_version"):
        problems.append("dist compatibility differs from root")
    actual = "unknown"
    if os.path.exists(STATE):
        try:
            with open(STATE, encoding="utf-8") as handle:
                actual = json.load(handle).get("productVersion", "unknown")
        except (OSError, ValueError):
            pass
    print("skill_version:", version, "| matrix rows:", len(matrix))
    print("verified_version:", (man.get("compatibility") or {}).get("verified_version"),
          "| local installed-state:", actual)
    if problems:
        print("compatibility check: FAIL", "; ".join(problems))
        return 1
    if actual == "unknown":
        print("compatibility check: BLOCKED - no local runtime evidence; static matrix OK")
    else:
        print("compatibility check: PASS (static matrix); runtime comparison:",
              "MATCH" if actual == (man.get("compatibility") or {}).get("verified_version") else "DIFF")
    return 0


if __name__ == "__main__":
    sys.exit(main())
