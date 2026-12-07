#!/usr/bin/env python3
"""结构测试入口：实际断言由统一验证框架提供（避免重复实现与口径漂移）。"""
import os
import runpy
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VALIDATOR = os.path.join(ROOT, "scripts", "validate-skill", "validate.py")


def main():
    sys.argv = [VALIDATOR, "--quick"]
    runpy.run_path(VALIDATOR, run_name="__main__")


if __name__ == "__main__":
    main()
