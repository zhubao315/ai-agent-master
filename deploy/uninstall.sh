#!/usr/bin/env bash
# 卸载 ai-agent-master（仅删除本技能，不触碰其它技能）
set -euo pipefail
SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
exec python3 "$SKILL_DIR/deploy/skill_api.py" delete
