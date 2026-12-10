#!/usr/bin/env python3
"""加速器筛选测试。"""

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from llm_capacity.data import load_records  # noqa: E402
from llm_capacity.accelerator_selector import select_accelerators, rank_candidates  # noqa: E402


CATALOG = ROOT / "references/llm-capacity/hardware/accelerator-catalog.yaml"


class TestAcceleratorCatalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = load_records(CATALOG, "accelerators")

    def test_cpu_host_excluded_by_default(self):
        candidates = select_accelerators(self.records, workload="inference")
        self.assertGreater(len(candidates), 20)
        self.assertFalse(any(r.get("device_type") == "cpu_host" for r in candidates))

    def test_graphics_excluded_by_default(self):
        candidates = select_accelerators(self.records, workload="inference")
        self.assertFalse(any(r.get("primary_workload") == "graphics" for r in candidates))

    def test_vendor_filter(self):
        candidates = select_accelerators(self.records, vendor="Huawei")
        self.assertTrue(any(r.get("id") == "ascend-910c" for r in candidates))
        self.assertFalse(any(r.get("vendor") == "NVIDIA" for r in candidates))

    def test_production_ready_filter(self):
        candidates = select_accelerators(self.records, production_ready=True)
        self.assertTrue(any(r.get("id") == "h200-sxm" for r in candidates))
        self.assertFalse(any(r.get("production_status") == "planned" for r in candidates))

    def test_rank_prefers_verified(self):
        candidates = rank_candidates(select_accelerators(self.records, vendor="Huawei"))
        self.assertEqual(candidates[0].get("confidence"), "A")


if __name__ == "__main__":
    unittest.main()
