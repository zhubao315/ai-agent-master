#!/usr/bin/env python3
"""机械采集资源基线（只读、无敏感信息）。参数列表形式，不使用 shell=True。"""
import datetime
import json
import subprocess


def run(argv):
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=30, check=True).stdout.strip()
    except Exception:
        return "unavailable"


def main():
    data = {"collected_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}
    data["kernel"] = run(["uname", "-sr"])
    data["cpu_cores"] = run(["nproc"])
    data["memory"] = run(["free", "-h"])
    data["gpu"] = run([
        "nvidia-smi", "--query-gpu=name,memory.total,memory.used,utilization.gpu",
        "--format=csv,noheader",
    ])
    data["disk"] = run(["df", "-h", "/", "/data"])
    data["docker"] = run([
        "docker", "ps", "--format", "{{.Names}}\t{{.Image}}\t{{.Status}}",
    ])
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
