#!/usr/bin/env python3
"""兼容矩阵硬门槛测试。"""

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from llm_capacity.data import load_records  # noqa: E402
from llm_capacity.engine_selector import ALLOWED_COMPAT  # noqa: E402

MATRIX = ROOT / "references/llm-capacity/compatibility/compatibility-matrix.yaml"


class TestCompatibilityMatrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load_records(MATRIX, "compatibility")

    def test_all_status_values_valid(self):
        for row in self.rows:
            self.assertIn(row["status"], ALLOWED_COMPAT | {"experimental", "planned", "unsupported", "unknown"})

    def test_h200_vllm_official(self):
        row = next(
            r for r in self.rows
            if r["accelerator_id"] == "h200-sxm" and r["engine_id"] == "vllm"
        )
        self.assertEqual(row["status"], "official_supported")
        self.assertTrue(row["evidence_url"])

    def test_tgi_unsupported(self):
        row = next(
            r for r in self.rows
            if r["accelerator_id"] == "h200-sxm" and r["engine_id"] == "tgi"
        )
        self.assertEqual(row["status"], "unsupported")

    def test_ascend_versions_pinned(self):
        row = next(
            r for r in self.rows
            if r["accelerator_id"] == "ascend-910c" and r["engine_id"] == "sglang-ascend"
        )
        self.assertIn("CANN", str(row["runtime_version"]))
        self.assertIn("算子", str(row.get("feature_support", "")))


if __name__ == "__main__":
    unittest.main()
