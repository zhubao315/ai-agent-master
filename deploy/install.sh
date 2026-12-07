#!/usr/bin/env bash
# ai-agent-master 原生安装：通过 Skillshub API 上传 SKILL.md
# 凭据只从环境变量读取：AI_AGENT_BASE_URL / AI_AGENT_USER / AI_AGENT_PASSWORD
# 目标默认 https://127.0.0.1:8060，不内嵌生产拓扑；默认校验 TLS。
set -euo pipefail
SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
exec python3 "$SKILL_DIR/deploy/skill_api.py" upload "$SKILL_DIR/SKILL.md"
