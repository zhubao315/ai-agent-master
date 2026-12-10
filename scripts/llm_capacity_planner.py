#!/usr/bin/env python3
"""llm-capacity-planner CLI 入口（薄封装）。

用法示例：
  python3 scripts/llm_capacity_planner.py models
  python3 scripts/llm_capacity_planner.py plan --model qwen2.5-7b --hardware h200-sxm --requests 50 --format markdown
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from llm_capacity.cli import main

raise SystemExit(main())
