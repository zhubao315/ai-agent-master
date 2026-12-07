#!/usr/bin/env python3
"""机械采集服务状态（只读）。参数列表形式，不使用 shell=True。"""
import datetime
import json
import os
import subprocess


def run(argv):
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=30, check=True).stdout.strip()
    except Exception:
        return "unavailable"


def main():
    data = {"collected_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}
    data["containers"] = run([
        "docker", "ps", "--filter", "name=ai-agent-dev-a-next",
        "--format", "{{.Names}}\t{{.Image}}\t{{.Status}}",
    ])
    pattern = os.environ.get("AI_AGENT_SERVICE_PATTERN", "ai-agent|docker-sandbox|containerd-sandbox|hugo")
    units = run(["systemctl", "list-units", "--type=service", "--all", "--no-pager"])
    data["systemd_units"] = _filter_lines(units, pattern)
    data["listeners"] = _filter_lines(run(["ss", "-ltnp"]), ":8060|:38060|:9090")
    print(json.dumps(data, ensure_ascii=False, indent=2))


def _filter_lines(text, pattern):
    import re
    try:
        return "\n".join(line for line in text.splitlines() if re.search(pattern, line, re.I))[:4000]
    except re.error:
        return ""


if __name__ == "__main__":
    main()
