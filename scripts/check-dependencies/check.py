#!/usr/bin/env python3
"""机械检查依赖与版本漂移（只读；不输出密钥）。参数列表形式，不使用 shell=True。"""
import datetime
import json
import os
import subprocess

STATE = os.environ.get("AI_AGENT_INSTALLED_STATE", "/data/ai-agent-next/installed-state.json")
FILTER = os.environ.get("AI_AGENT_CONTAINER_FILTER", "ai-agent-dev-a-next")


def run(argv):
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=30, check=True).stdout.strip()
    except Exception:
        return ""


def main():
    data = {
        "installed_state": None,
        "images": [],
        "checked_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    if os.path.exists(STATE):
        try:
            with open(STATE, encoding="utf-8") as fh:
                obj = json.load(fh)
            data["installed_state"] = {
                "productVersion": obj.get("productVersion"),
                "pending": obj.get("pending"),
            }
        except (OSError, ValueError):
            pass
    output = run(["docker", "ps", "--filter", "name=" + FILTER, "--format", "{{.Names}}: {{.Image}}"])
    data["images"] = output.splitlines()
    data["health_endpoint"] = (
        "from AI_AGENT_BASE_URL (default https://127.0.0.1:8060/api/health); "
        "this script sends no credentials"
    )
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
