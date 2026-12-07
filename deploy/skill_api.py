#!/usr/bin/env python3
"""Skillshub API 公共客户端：鉴权、上传、读取、删除、健康检查。

安全约束：
- 凭据只从环境变量读取（AI_AGENT_USER / AI_AGENT_PASSWORD），不进入 argv、日志或文件。
- 默认校验证书；仅当显式设置 AI_AGENT_INSECURE_TLS=1 时关闭校验并打印警告。
- 输出不包含 Token、Cookie、密码或技能正文。
- 目标由 AI_AGENT_BASE_URL 指定，默认 127.0.0.1，不内嵌任何生产拓扑。
"""
import http.cookiejar
import json
import os
import ssl
import sys
import urllib.error
import urllib.request
import uuid

BASE = os.environ.get("AI_AGENT_BASE_URL", "https://127.0.0.1:8060").rstrip("/")
USER = os.environ.get("AI_AGENT_USER", "")
PASSWORD = os.environ.get("AI_AGENT_PASSWORD", "")
SKILL = os.environ.get("AI_AGENT_SKILL_NAME", "ai-agent-master")
INSECURE = os.environ.get("AI_AGENT_INSECURE_TLS") == "1"


def die(msg, code=1):
    print("error: " + str(msg), file=sys.stderr)
    raise SystemExit(code)


def ssl_context():
    if INSECURE:
        print("WARNING: TLS certificate verification disabled by AI_AGENT_INSECURE_TLS=1", file=sys.stderr)
        return ssl._create_unverified_context()
    return ssl.create_default_context()


def build_opener():
    jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ssl_context()),
        urllib.request.HTTPCookieProcessor(jar),
    )


def call(opener, method, path, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers={"Content-Type": "application/json"} if data else {},
        method=method,
    )
    try:
        with opener.open(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        die("HTTP {0} on {1} {2}".format(exc.code, method, path))
    except Exception as exc:
        die("request failed on {0} {1}: {2}".format(method, path, type(exc).__name__))
    try:
        return json.loads(raw)
    except ValueError:
        return {"raw": raw[:200]}


def login(opener):
    if not USER or not PASSWORD:
        die("AI_AGENT_USER and AI_AGENT_PASSWORD must be provided via environment")
    device = {
        "clientType": "browser",
        "terminalId": str(uuid.uuid4()),
        "name": "Skill Installer",
        "platform": "Linux",
        "appVersion": "",
    }
    call(opener, "POST", "/api/auth/login", {"userId": USER, "password": PASSWORD, "device": device})


def main():
    if len(sys.argv) < 2:
        die("usage: skill_api.py <login|upload|get|delete|health> [local-file]")
    cmd = sys.argv[1]
    opener = build_opener()
    if cmd == "health":
        result = call(opener, "GET", "/api/health")
        print(json.dumps({"ok": result.get("ok"), "model": result.get("model")}, ensure_ascii=False))
        return
    login(opener)
    if cmd == "login":
        print(json.dumps({"login": "ok"}))
    elif cmd == "upload":
        if len(sys.argv) < 3:
            die("upload requires local SKILL.md path")
        with open(sys.argv[2], encoding="utf-8") as fh:
            content = fh.read()
        result = call(opener, "POST", "/api/skillshub/private/upload",
                      {"content": content, "overwrite": True})
        print(json.dumps({"upload": "ok", "response": str(result)[:200]}, ensure_ascii=False))
    elif cmd == "get":
        result = call(opener, "GET", "/api/skillshub/private/" + SKILL)
        out = {"found": bool(result.get("ok")), "skillName": result.get("skillName")}
        if len(sys.argv) >= 3:
            with open(sys.argv[2], encoding="utf-8") as fh:
                out["content_matches_local"] = result.get("content", "") == fh.read()
        print(json.dumps(out, ensure_ascii=False))
        if not out["found"]:
            die("skill not found")
    elif cmd == "delete":
        call(opener, "DELETE", "/api/skillshub/private/" + SKILL)
        print(json.dumps({"delete": "ok", "skill": SKILL}))
    else:
        die("unknown command: " + cmd)


if __name__ == "__main__":
    main()
