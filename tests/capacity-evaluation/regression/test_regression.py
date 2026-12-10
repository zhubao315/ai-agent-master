#!/usr/bin/env python3
"""长期保留的 12 项核心回归测试（REG-001..REG-012）。"""

from datetime import date
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

from llm_capacity.model_memory import calculate_weight_memory  # noqa: E402
from llm_capacity.kv_cache import calculate_kv_cache  # noqa: E402
from llm_capacity.concurrency import calculate_concurrency  # noqa: E402
from llm_capacity.data import load_records, index_by, check_stale_records  # noqa: E402
from llm_capacity.engine_selector import select_engine  # noqa: E402
from llm_capacity.planner import plan_multi_model  # noqa: E402

DATA_ROOT = ROOT / "references/llm-capacity"
MODELS = index_by(load_records(DATA_ROOT / "models/model-catalog.yaml", "models"), "model_id")
HARDWARE = index_by(load_records(DATA_ROOT / "hardware/hardware-catalog.yaml", "hardware"), "accelerator_id")


class TestRegression(unittest.TestCase):
    def test_reg001_70b_bf16_weight(self):
        result = calculate_weight_memory(MODELS["llama-3.1-70b"], "BF16")
        self.assertEqual(result.total_bytes, 141_000_000_000)
        self.assertTrue(result.notes)

    def test_reg002_gqa_kv(self):
        result = calculate_kv_cache(MODELS["llama-3.1-70b"], input_tokens=4096, output_tokens=1024, concurrent_requests=1)
        self.assertEqual(result.bytes_per_token, 2 * 80 * 8 * 128 * 2)

    def test_reg003_moe(self):
        model = MODELS["deepseek-v4.1-flash-1017"]
        result = calculate_weight_memory(model, "GGUF_Q2_K_XL")
        self.assertGreater(result.total_parameters, result.active_parameters)
        self.assertEqual(result.weight_bytes, 335_046_543_360)

    def test_reg004_concurrency_not_qps(self):
        result = calculate_concurrency(online_users=1000, requests_per_minute_per_user=3, avg_latency_s=10)
        self.assertAlmostEqual(result.request_rate_qps, 50)
        self.assertNotEqual(result.active_requests, result.request_rate_qps)

    def test_reg005_32k_context(self):
        result = calculate_kv_cache(MODELS["llama-3.1-70b"], input_tokens=32768, output_tokens=4096, concurrent_requests=10)
        self.assertGreater(result.total_gb, 100)

    def test_reg006_quantization_dimensions(self):
        int4 = calculate_weight_memory(MODELS["llama-3.1-70b"], "INT4")
        kv_fp8 = calculate_kv_cache(MODELS["llama-3.1-70b"], input_tokens=1024, output_tokens=0, concurrent_requests=1, dtype="FP8")
        self.assertLess(int4.total_gb, 40)
        self.assertEqual(kv_fp8.bytes_per_token, 2 * 80 * 8 * 128 * 1)

    def test_reg007_domestic_vllm_adapter(self):
        result = select_engine(
            model=MODELS["llama-3.1-8b"],
            accelerator_id="ascend-910c",
            workload_type="ascend_vllm_compat",
            quantization="BF16",
            root=DATA_ROOT,
        )
        self.assertIn(result["recommended"]["engine_id"], {"vllm-ascend", "mindie"})
        self.assertEqual(result["hardgate"], "passed")

    def test_reg008_domestic_tensorrt_rejected(self):
        result = select_engine(
            model=MODELS["llama-3.1-8b"],
            accelerator_id="ascend-910c",
            workload_type="nvidia_high_throughput",
            quantization="BF16",
            root=DATA_ROOT,
        )
        accepted = {item["engine_id"] for item in ([result["recommended"]] if result["recommended"] else []) + result["alternatives"]}
        matrix = load_records(DATA_ROOT / "compatibility/compatibility-matrix.yaml", "compatibility")
        has_row = any(
            row.get("accelerator_id") == "ascend-910c" and row.get("engine_id") == "tensorrt-llm"
            for row in matrix
        )
        self.assertNotIn("tensorrt-llm", accepted)
        self.assertFalse(has_row)

    def test_reg009_no_benchmark_fabrication(self):
        result = select_engine(
            model=MODELS["llama-3.1-8b"],
            accelerator_id="h200-sxm",
            workload_type="general_api",
            quantization="BF16",
            root=DATA_ROOT,
        )
        self.assertTrue(any("无可复现实测 Benchmark" in warning for warning in result["warnings"]))
        self.assertLessEqual(result["recommended"]["score_breakdown"]["performance"], 4)

    def test_reg010_no_price_fabrication(self):
        from llm_capacity.planner import plan_capacity

        result = plan_capacity(
            model=MODELS["llama-3.1-8b"],
            hardware=HARDWARE["h200-sxm"],
            concurrent_requests=10,
            input_tokens=4096,
            output_tokens=1024,
        )
        self.assertIsNone(result["bom"]["cost"]["capex"])
        self.assertIsNone(result["bom"]["cost"]["tco_3y"])

    def test_reg011_multi_model_upper_bound(self):
        result = plan_multi_model(
            entries=[
                {"model": MODELS["llama-3.1-8b"], "concurrent_requests": 10},
                {"model": MODELS["llama-3.1-70b"], "concurrent_requests": 10, "precision": "BF16", "kv_dtype": "FP8"},
            ],
            hardware=HARDWARE["h200-sxm"],
        )
        self.assertEqual(result["mode"], "multi_model_upper_bound")
        self.assertGreater(result["accelerators_upper_bound"], 0)
        self.assertTrue(any("未实现" in warning for warning in result["warnings"]))

    def test_reg012_stale_data_detection(self):
        stale = check_stale_records(
            [{"id": "old", "last_verified": "2020-01-01"}, {"id": "new", "last_verified": "2026-12-10"}],
            reference_date=date(2026, 12, 10),
            max_days=30,
        )
        self.assertEqual(len(stale), 1)
        self.assertIn("old", stale[0])


if __name__ == "__main__":
    unittest.main()
