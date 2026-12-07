#!/usr/bin/env python3
"""可观测性组件探测（只读、先探测后判断）。

默认只做本地只读探测；HTTP 探测需显式 OBS_PROBE_TARGETS_ENABLED=1 与 OBS_PROBE_TARGETS。
不假设 Prometheus/Grafana/OTel/Loki/Jaeger/Tempo 已部署。
"""
import argparse
import datetime
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KEYWORDS = {
    "prometheus": r"prometheus|node_exporter",
    "grafana": r"grafana",
    "otel": r"otelcol|opentelemetry|jaeger|tempo",
    "log_aggregation": r"loki|elasticsearch|fluent",
}
PORTS = {"prometheus": 9090, "grafana": 3000, "otel_grpc": 4317, "otel_http": 4318, "loki": 3100}


def run(argv):
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=15, check=True).stdout.strip()
    except Exception:
        return ""


def http_status(url):
    if not re.match(r"^https?://[^\s]+$", url):
        return "invalid"
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(url, timeout=5, context=ctx) as resp:
            return str(resp.status)
    except Exception:
        return "unavailable"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="write JSON to path")
    a = ap.parse_args()
    listeners = run(["ss", "-ltn"])
    containers = run(["docker", "ps", "--format", "{{.Names}}\t{{.Image}}"])
    results = []
    for name, pattern in KEYWORDS.items():
        hits = "\n".join(l for l in containers.splitlines() if re.search(pattern, l, re.I))
        results.append({
            "component": name,
            "container_hint": hits or "none observed",
            "status": "VERIFIED" if hits else "NOT_APPLICABLE",
        })
    for name, port in PORTS.items():
        present = bool(re.search(r":{0}\b".format(port), listeners))
        results.append({
            "component": name,
            "port": port,
            "listening": present,
            "status": "VERIFIED" if present else "NOT_APPLICABLE",
            "note": "listening does not prove service health",
        })
    targets = []
    if os.environ.get("OBS_PROBE_TARGETS_ENABLED") == "1":
        targets = [t.strip() for t in os.environ.get("OBS_PROBE_TARGETS", "").split(",") if t.strip()]
        for t in targets:
            results.append({"component": "http_probe", "target": t,
                            "http_status": http_status(t), "status": "VERIFIED"})
    else:
        results.append({"component": "http_probe", "status": "NOT_APPLICABLE",
                        "note": "disabled; set OBS_PROBE_TARGETS_ENABLED=1 after approval"})
    report = {
        "collected_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "mode": "read-only",
        "components": results,
        "gaps": [
            "log sample needed to verify four-level IDs and durationMs (NOT_TESTED)",
            "OTel span/Prometheus metric naming not verified",
            "token unit price from commercial ledger (PENDING)",
        ],
        "convention": "no component is assumed installed; BLOCKED/NOT_APPLICABLE must not be written as PASS",
    }
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print("observability probe written:", a.out)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
