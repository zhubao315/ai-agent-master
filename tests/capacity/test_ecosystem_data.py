#!/usr/bin/env python3
"""V1.2 生态数据库校验测试。"""

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from llm_capacity.data import validate_ecosystem_data  # noqa: E402


class TestEcosystemData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = validate_ecosystem_data(ROOT / "references" / "llm-capacity")

    def test_no_errors(self):
        self.assertEqual(self.report["errors"], [])

    def test_counts(self):
        counts = self.report["counts"]
        self.assertGreaterEqual(counts.get("accelerators", 0), 40)
        self.assertGreaterEqual(counts.get("engines", 0), 20)
        self.assertGreaterEqual(counts.get("compatibility", 0), 15)
        self.assertEqual(counts.get("benchmarks", 0), 0)

    def test_no_benchmark_warning(self):
        self.assertTrue(any("无实测记录" in warning for warning in self.report["warnings"]))


if __name__ == "__main__":
    unittest.main()
