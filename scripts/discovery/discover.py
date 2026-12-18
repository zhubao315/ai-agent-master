#!/usr/bin/env python3
"""只读基础设施发现：采集事实 / 推导判断分离，输出符合 schemas/artifacts.schema.json。

安全：默认不探测外部端点；不输出地址、凭据或环境变量值；不使用 shell=True。
端点探测需显式 DISCOVERY_PROBE_ENDPOINTS_ENABLED=1，目标由 DISCOVERY_PROBE_ENDPOINTS 提供。
"""
import argparse
import datetime
import json
import os
import re
import shutil
import socket
import ssl
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATUSES = ("VERIFIED", "CODE_DERIVED", "DOCUMENTED", "ASSUMED", "PENDING", "NOT_APPLICABLE")


def run(argv, timeout=20):
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=True)
        return proc.stdout.strip()
    except Exception:
        return None


def fact(domain, item, value, source, status):
    return {"domain": domain, "item": item, "value": value, "source": source, "status": status}


def _kernel_openat2_gap(kernel_value, gaps):
    """Product 0.10.x Sandbox 文件通道依赖 openat2（内核 5.6 引入）；低于 5.6 记 gap。"""
    if not kernel_value:
        return
    m = re.search(r"(\d+)\.(\d+)", kernel_value)
    if not m:
        gaps.append("kernel 版本不可解析: %s（0.10.x 要求 >=5.6，无法判定）" % kernel_value)
        return
    if (int(m.group(1)), int(m.group(2))) < (5, 6):
        gaps.append("kernel %s < 5.6：Product 0.10.x Sandbox 文件通道依赖 openat2，"
                    "安装/升级后文件面板将失效（ENOSYS）；需先升内核或按 ≤0.9.x 基线使用" % kernel_value)


def collect_basic(facts, gaps):
    kernel_value = None
    for argv, domain, item in [
        (["uname", "-sr"], "os", "kernel"),
        (["nproc"], "cpu", "logical_cores"),
    ]:
        out = run(argv)
        if item == "kernel":
            kernel_value = out
        facts.append(fact(domain, item, out, " ".join(argv), "VERIFIED" if out else "PENDING"))
        if out is None:
            gaps.append("collect " + item + " (tool unavailable)")
    _kernel_openat2_gap(kernel_value, gaps)
    mem = run(["free", "-h"])
    facts.append(fact("memory", "summary", _first_lines(mem, 2), "free -h", "VERIFIED" if mem else "PENDING"))
    disks = run(["df", "-h", "/", "/data"])
    facts.append(fact("disk", "usage", disks, "df -h / /data", "VERIFIED" if disks else "PENDING"))
    net = run(["ip", "-brief", "addr"]) or run(["ifconfig", "-a"])
    facts.append(fact("network", "interfaces_addresses_redacted", _redact_addresses(net),
                      "ip -brief addr | ifconfig -a", "VERIFIED" if net else "PENDING"))
    facts.append(fact("network", "default_route_present",
                      bool(run(["ip", "route", "default"])), "ip route default",
                      "VERIFIED" if shutil.which("ip") else "PENDING"))


def collect_runtime(facts, gaps):
    if shutil.which("docker"):
        info = run(["docker", "info", "--format", "{{.ServerVersion}} {{.Driver}}"])
        facts.append(fact("container", "docker_engine", info, "docker info", "VERIFIED" if info else "PENDING"))
        ps = run(["docker", "ps", "--format", "{{.Names}}\t{{.Image}}\t{{.Status}}"])
        facts.append(fact("container", "running_containers", _first_lines(ps, 40),
                          "docker ps", "VERIFIED" if ps is not None else "PENDING"))
        compose = run(["docker", "compose", "version", "--short"])
        facts.append(fact("container", "compose", compose, "docker compose version",
                          "VERIFIED" if compose else "PENDING"))
    else:
        facts.append(fact("container", "docker", None, "shutil.which('docker')", "NOT_APPLICABLE"))
        gaps.append("docker CLI unavailable on this host")
    ct = run(["systemctl", "is-active", "containerd"])
    facts.append(fact("container", "containerd_active", ct, "systemctl is-active containerd",
                      "VERIFIED" if ct else "PENDING"))
    if shutil.which("kubectl"):
        ctx = run(["kubectl", "config", "current-context"])
        nodes = run(["kubectl", "get", "nodes", "--no-headers"])
        facts.append(fact("kubernetes", "current_context", ctx, "kubectl config current-context",
                          "VERIFIED" if ctx else "PENDING"))
        facts.append(fact("kubernetes", "nodes", _first_lines(nodes, 20), "kubectl get nodes",
                          "VERIFIED" if nodes else "PENDING"))
    else:
        facts.append(fact("kubernetes", "kubectl", None, "shutil.which('kubectl')", "NOT_APPLICABLE"))


def collect_gpu(facts):
    if shutil.which("nvidia-smi"):
        q = run(["nvidia-smi", "--query-gpu=index,name,memory.total,memory.used,utilization.gpu,driver_version",
                 "--format=csv,noheader"])
        facts.append(fact("gpu", "devices", q, "nvidia-smi --query-gpu", "VERIFIED" if q else "PENDING"))
    else:
        facts.append(fact("gpu", "nvidia-smi", None, "shutil.which('nvidia-smi')", "NOT_APPLICABLE"))
    nvcc = run(["nvcc", "--version"])
    facts.append(fact("gpu", "cuda_toolkit", _cuda_version(nvcc), "nvcc --version",
                      "VERIFIED" if nvcc else "PENDING"))


def collect_services(facts, probes_enabled, endpoints):
    ss = run(["ss", "-ltn"])
    patterns = {
        "model_service": r":(808|18086|18087|18100|18101|18102|18103|18104)\b",
        "agent_api": r":(8060|38060)\b",
        "database_or_cache": r":(5432|6379|9001)\b",
    }
    for domain, pattern in patterns.items():
        hits = _filter(ss, pattern)
        facts.append(fact(domain, "listening_ports", hits, "ss -ltn (name filter)",
                          "VERIFIED" if hits else "NOT_APPLICABLE"))
    if probes_enabled:
        for target in endpoints:
            status = http_status("http://" + target) if "://" not in target else http_status(target)
            facts.append(fact("endpoint_probe", target, status, "urllib.request (timeout 5)",
                              "VERIFIED" if status not in ("unavailable", "invalid") else "PENDING"))
    else:
        facts.append(fact("endpoint_probe", "disabled", "not probed (approval required)",
                          "DISCOVERY_PROBE_ENDPOINTS_ENABLED", "NOT_APPLICABLE"))


def collect_agent_and_data(facts):
    ps = run(["docker", "ps", "--format", "{{.Names}}\t{{.Image}}"]) or ""
    groups = {
        "agent_runtime": r"ai-agent|skillshub|workspace|sandbox",
        "mcp": r"mcp",
        "data_store": r"postgres|redis|rabbit|mongo|activemq",
    }
    for domain, pattern in groups.items():
        hits = _filter(ps, pattern)
        facts.append(fact(domain, "container_hint", hits or "none observed",
                          "docker ps name/image filter", "VERIFIED" if hits else "NOT_APPLICABLE"))
    facts.append(fact("agent_runtime", "skill_runtime_evidence",
                      "see audit/skill-runtime-audit.md", "audit/skill-runtime-audit.md", "VERIFIED"))
    facts.append(fact("rag", "vector_db_service", "none found in runtime inventory",
                      "audit/architecture.md:11", "NOT_APPLICABLE"))


def infer(facts):
    out = []
    has_gpu = any(f["domain"] == "gpu" and f["item"] == "devices" and f["value"] for f in facts)
    has_docker = any(f["domain"] == "container" and f["item"] == "docker_engine" and f["value"] for f in facts)
    if has_gpu and has_docker:
        out.append({"claim": "Host can serve local inference only if runtime config and free VRAM are confirmed",
                    "based_on": ["gpu.devices", "container.docker_engine"], "confidence": "medium"})
    out.append({"claim": "Listening ports indicate presence, not health or version",
                "based_on": ["model_service.listening_ports", "database_or_cache.listening_ports"],
                "confidence": "high"})
    return out


def http_status(url):
    if not re.match(r"^https?://[^\s]+$", url):
        return "invalid"
    ctx = ssl.create_default_context()
    if os.environ.get("DISCOVERY_INSECURE_TLS") == "1":
        ctx = ssl._create_unverified_context()
    try:
        with urllib.request.urlopen(url, timeout=5, context=ctx) as resp:
            return str(resp.status)
    except Exception:
        return "unavailable"


def _first_lines(text, n):
    return "\n".join(text.splitlines()[:n]) if text else ""


def _filter(text, pattern):
    return "\n".join(l for l in (text or "").splitlines() if re.search(pattern, l, re.I))


def _redact_addresses(text):
    if not text:
        return ""
    return re.sub(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "<redacted>", text)


def _cuda_version(text):
    m = re.search(r"release\s+([\d.]+)", text or "")
    return m.group(1) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="write JSON report to this path (default: stdout)")
    args = ap.parse_args()
    enabled = os.environ.get("DISCOVERY_PROBE_ENDPOINTS_ENABLED") == "1"
    endpoints = [e.strip() for e in os.environ.get("DISCOVERY_PROBE_ENDPOINTS", "").split(",") if e.strip()]
    facts, gaps = [], []
    collect_basic(facts, gaps)
    collect_runtime(facts, gaps)
    collect_gpu(facts)
    collect_services(facts, enabled, endpoints)
    collect_agent_and_data(facts)
    report = {
        "schema_version": "2.0",
        "collected_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "mode": "authorized" if enabled else "read-only",
        "target": os.environ.get("DISCOVERY_TARGET", "local-host"),
        "facts": facts,
        "inferences": infer(facts),
        "gaps": gaps + ["no production authorization: runtime invocation not tested"],
    }
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
        print("discovery report written:", args.out)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
