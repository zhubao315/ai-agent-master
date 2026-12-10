#!/usr/bin/env python3
"""模型权重显存计算测试。"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))

from llm_capacity.model_memory import calculate_weight_memory, UnsupportedPrecision  # noqa: E402


class TestModelMemory(unittest.TestCase):
    def test_dense_bf16_70b(self):
        model = {"model_id": "test-70b", "architecture": "dense", "total_parameters": 70_000_000_000, "confidence": "C"}
        result = calculate_weight_memory(model, "BF16")
        self.assertEqual(result.total_bytes, 140_000_000_000)
        self.assertAlmostEqual(result.total_gb, 140.0, places=2)
        self.assertAlmostEqual(result.total_gib, 130.42, places=1)
        self.assertEqual(result.confidence, "C")

    def test_precision_table(self):
        model = {"model_id": "test-70b", "architecture": "dense", "total_parameters": 70_000_000_000}
        expected = {"BF16": 140.0, "FP8": 70.0, "INT4": 35.0}
        for precision, gb in expected.items():
            with self.subTest(precision=precision):
                self.assertAlmostEqual(calculate_weight_memory(model, precision).total_gb, gb, places=2)

    def test_moe_uses_total_not_active_parameters(self):
        model = {
            "model_id": "test-moe",
            "architecture": "moe",
            "total_parameters": 235_000_000_000,
            "active_parameters": 22_000_000_000,
        }
        result = calculate_weight_memory(model, "BF16")
        self.assertEqual(result.weight_bytes, 470_000_000_000)
        self.assertTrue(any("total_parameters" in note for note in result.notes))

    def test_explicit_weight_override(self):
        model = {"model_id": "test-7b", "architecture": "dense", "total_parameters": 7_000_000_000}
        result = calculate_weight_memory(model, "AWQ", total_bytes_override=4_000_000_000)
        self.assertEqual(result.total_bytes, 4_000_000_000)

    def test_weight_override_without_parameters(self):
        model = {
            "model_id": "test-quantized",
            "architecture": "dense",
            "weight_bytes_by_precision": {"GGUF_Q4_K_XL": 21_000_000_000},
        }
        result = calculate_weight_memory(model, "GGUF_Q4_K_XL")
        self.assertEqual(result.total_bytes, 21_000_000_000)
        self.assertIsNone(result.total_parameters)

    def test_unknown_precision_rejected(self):
        model = {"model_id": "test-7b", "architecture": "dense", "total_parameters": 7_000_000_000}
        with self.assertRaises(UnsupportedPrecision):
            calculate_weight_memory(model, "NOT_A_PRECISION")


if __name__ == "__main__":
    unittest.main()
