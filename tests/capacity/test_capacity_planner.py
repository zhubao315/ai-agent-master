#!/usr/bin/env python3
"""容量规划编排测试。"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))

from llm_capacity.planner import plan_capacity  # noqa: E402


MODEL = {
    "model_id": "test-70b",
    "vendor": "test",
    "architecture": "dense",
    "attention_type": "gqa",
    "total_parameters": 70_000_000_000,
    "num_hidden_layers": 32,
    "num_attention_heads": 32,
    "num_key_value_heads": 8,
    "head_dim": 128,
    "confidence": "B",
}
HARDWARE = {
    "accelerator_id": "test-h200",
    "vendor": "NVIDIA",
    "product_name": "Test H200",
    "product_form": "accelerator",
    "memory_capacity_gb": 141,
    "interconnect": "NVLink",
    "power_watts": 700,
    "accelerators_per_node": 8,
    "confidence": "A",
}


class TestCapacityPlanner(unittest.TestCase):
    def test_memory_lower_bound_only(self):
        result = plan_capacity(
            model=MODEL,
            hardware=HARDWARE,
            concurrent_requests=50,
            input_tokens=4096,
            output_tokens=1024,
        )
        self.assertEqual(result["memory"]["memory_bound_accelerators"], 2)
        self.assertIsNone(result["throughput"]["final_accelerators"])
        self.assertIn("不能作为最终卡数", " ".join(result["warnings"]))

    def test_with_measured_throughput(self):
        result = plan_capacity(
            model=MODEL,
            hardware=HARDWARE,
            concurrent_requests=50,
            input_tokens=4096,
            output_tokens=1024,
            measured_decode_tps_per_accelerator=3000,
            measured_prefill_tps_per_accelerator=20000,
        )
        self.assertEqual(result["throughput"]["decode_bound_accelerators"], 18)
        self.assertEqual(result["throughput"]["prefill_bound_accelerators"], 11)
        self.assertEqual(result["throughput"]["final_accelerators"], 18)
        self.assertEqual(result["bom"]["servers"]["count"], 3)
        self.assertEqual(result["confidence"], "B")

    def test_online_users_conversion(self):
        result = plan_capacity(
            model=MODEL,
            hardware=HARDWARE,
            online_users=1000,
            requests_per_minute_per_user=3,
            avg_latency_s=30,
            input_tokens=4096,
            output_tokens=1024,
        )
        self.assertEqual(result["requirements"]["concurrent_requests"], 1500)
        self.assertGreater(result["memory"]["memory_bound_accelerators"], 2)

    def test_unverified_hardware_caps_confidence(self):
        weak = {**HARDWARE, "confidence": "D", "status": "needs_verification"}
        result = plan_capacity(model=MODEL, hardware=weak, concurrent_requests=1)
        self.assertEqual(result["confidence"], "D")

    def test_missing_concurrency_input_rejected(self):
        with self.assertRaises(ValueError):
            plan_capacity(model=MODEL, hardware=HARDWARE)


if __name__ == "__main__":
    unittest.main()
