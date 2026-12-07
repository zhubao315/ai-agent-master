#!/usr/bin/env bash
# 验证安装：读取技能内容并与本地 SKILL.md 比对，再做一次版本兼容与健康检查
set -euo pipefail
SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
python3 "$SKILL_DIR/deploy/skill_api.py" get "$SKILL_DIR/SKILL.md"
python3 "$SKILL_DIR/deploy/skill_api.py" health
python3 "$SKILL_DIR/scripts/validate-skill/validate.py" --quick
