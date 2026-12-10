#!/usr/bin/env python3
"""数据库校验测试：使用真实数据目录，确保 A/B 记录可追溯。"""

import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from llm_capacity.data import validate_data_root  # noqa: E402


class TestDataValidation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = validate_data_root(ROOT / "references" / "llm-capacity")

    def test_no_errors(self):
        self.assertEqual(self.report["errors"], [])

    def test_counts(self):
        counts = self.report["counts"]
        self.assertGreaterEqual(counts.get("models", 0), 4)
        self.assertGreaterEqual(counts.get("hardware", 0), 6)
        self.assertGreaterEqual(counts.get("frameworks", 0), 4)
        self.assertGreaterEqual(counts.get("sources", 0), 15)

    def test_unverified_950dt_is_d_grade(self):
        from llm_capacity.data import load_records, index_by

        records = load_records(ROOT / "references/llm-capacity/hardware/hardware-catalog.yaml", "hardware")
        record = index_by(records, "accelerator_id")["ascend-950dt"]
        self.assertEqual(record["confidence"], "D")
        self.assertEqual(record["status"], "unverified_official")


if __name__ == "__main__":
    unittest.main()
