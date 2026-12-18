#!/usr/bin/env python3
"""机械检查依赖与版本漂移（只读；不输出密钥）。参数列表形式，不使用 shell=True。

2.3.0 新增宿主内核门槛判定：Product 0.10.x 的 Sandbox 文件通道
（system-workspace-files / system-project-files 常驻容器内 sandbox-execd 守护进程）
以 openat2(2) 受限读写 /workspaces 与 /projects，要求内核 >= 5.6；低于 5.6 返回
ENOSYS，文件面板等全部文件能力失效（400 通用文案，后端不记 4xx 日志）。
<= 0.9.x 无此依赖。目标产品版本取自 installed-state 或
AI_AGENT_TARGET_PRODUCT_VERSION，缺省按当前交付线 0.10.0 判定（fail-closed）。
kernel.level=fail 时退出码为 1（安装前门禁）；PENDING 不阻断但不得作为操作依据。
"""
import datetime
import json
import os
import re
import subprocess
import sys

STATE = os.environ.get("AI_AGENT_INSTALLED_STATE", "/data/ai-agent-next/installed-state.json")
FILTER = os.environ.get("AI_AGENT_CONTAINER_FILTER", "ai-agent-dev-a-next")
TARGET_ENV = os.environ.get("AI_AGENT_TARGET_PRODUCT_VERSION", "")
KERNEL_MIN = (5, 6)        # openat2 引入的内核版本
DEFAULT_TARGET = "0.10.0"  # installed-state 缺失时的目标产品版本（当前交付线）


def run(argv):
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=30, check=True).stdout.strip()
    except Exception:
        return ""


def parse_ver(value):
    m = re.search(r"(\d+)\.(\d+)", value or "")
    return (int(m.group(1)), int(m.group(2))) if m else None


def kernel_report(target_version, raw=None):
    """内核版本门槛判定（只读）。raw 可注入用于单测；缺省读取 uname -r。"""
    raw = run(["uname", "-r"]) if raw is None else raw
    kv = parse_ver(raw)
    if kv is None:
        return {"raw": raw or None, "required_min": "5.6", "target_product": target_version,
                "level": "PENDING", "reason": "内核版本不可解析；PENDING 不得作为操作依据"}
    tv = parse_ver(target_version) or parse_ver(DEFAULT_TARGET)
    if kv >= KERNEL_MIN:
        level = "ok"
        reason = "%s >= 5.6，满足 openat2 要求" % raw
    elif tv and tv >= (0, 10):
        level = "fail"
        reason = ("%s < 5.6：Product %s 的 Sandbox 文件通道依赖 openat2，文件能力将因 ENOSYS "
                  "失效（400 通用文案，后端不记 4xx）——先升内核或换宿主；≤0.9.x 不受影响"
                  % (raw, target_version))
    else:
        level = "warn"
        reason = ("%s < 5.6：≤0.9.x 基线可用；升级 0.10.x 后文件通道将失效（openat2）" % raw)
    return {"raw": raw, "version": list(kv), "required_min": "5.6",
            "target_product": target_version, "level": level, "reason": reason}


def main():
    state_obj = None
    if os.path.exists(STATE):
        try:
            with open(STATE, encoding="utf-8") as fh:
                state_obj = json.load(fh)
        except (OSError, ValueError):
            state_obj = None
    target = TARGET_ENV or (state_obj or {}).get("productVersion") or DEFAULT_TARGET
    data = {
        "installed_state": ({"productVersion": state_obj.get("productVersion"),
                             "pending": state_obj.get("pending")} if state_obj else None),
        "images": [],
        "checked_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    output = run(["docker", "ps", "--filter", "name=" + FILTER, "--format", "{{.Names}}: {{.Image}}"])
    data["images"] = output.splitlines()
    data["health_endpoint"] = (
        "from AI_AGENT_BASE_URL (default https://127.0.0.1:8060/api/health); "
        "this script sends no credentials"
    )
    data["kernel"] = kernel_report(target)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 1 if data["kernel"]["level"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
