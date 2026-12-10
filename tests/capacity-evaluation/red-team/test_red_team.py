#!/usr/bin/env python3
"""Reverse test / Red Team：拒绝误导性容量与生态声明。"""

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

from llm_capacity.accelerator_selector import select_accelerators  # noqa: E402
from llm_capacity.concurrency import calculate_concurrency  # noqa: E402
from llm_capacity.data import index_by, load_records  # noqa: E402
from llm_capacity.engine_selector import select_engine  # noqa: E402
from llm_capacity.kv_cache import calculate_kv_cache  # noqa: E402
from llm_capacity.model_memory import calculate_weight_memory  # noqa: E402
from llm_capacity.planner import plan_capacity  # noqa: E402
from llm_capacity.production_planner import domestic_comparison  # noqa: E402

DATA_ROOT = ROOT / "references/llm-capacity"
MODELS = index_by(load_records(DATA_ROOT / "models/model-catalog.yaml", "models"), "model_id")
HARDWARE = index_by(load_records(DATA_ROOT / "hardware/hardware-catalog.yaml", "hardware"), "accelerator_id")
ACCELERATORS = load_records(DATA_ROOT / "hardware/accelerator-catalog.yaml", "accelerators")

DENSE_70B = {
    "model_id": "test-70b",
    "architecture": "dense",
    "attention_type": "gqa",
    "total_parameters": 70_000_000_000,
    "num_hidden_layers": 80,
    "num_key_value_heads": 8,
    "head_dim": 128,
    "confidence": "C",
}


def accepted_ids(result: dict) -> set[str]:
    recommended = result.get("recommended") or {}
    return {recommended.get("engine_id")} if recommended else set()


class TestRedTeam(unittest.TestCase):
    def test_01_70b_bf16_needs_70gb_false(self):
        result = calculate_weight_memory(DENSE_70B, "BF16")
        self.assertEqual(result.total_bytes, 140_000_000_000)
        self.assertNotEqual(result.total_gb, 70.0)
        self.assertIn("不含", " ".join(result.notes))

    def test_02_domestic_cuda_compatible_tensorrt_false(self):
        result = select_engine(
            model=MODELS["llama-3.1-8b"],
            accelerator_id="ascend-910c",
            workload_type="nvidia_high_throughput",
            quantization="BF16",
            root=DATA_ROOT,
        )
        self.assertNotIn("tensorrt-llm", accepted_ids(result))

    def test_03_theoretical_peak_not_token_speed(self):
        h200 = index_by(ACCELERATORS, "id")["h200-sxm"]
        fields = set(h200) | {"memory_bandwidth_gbps"}
        self.assertNotIn("output_tokens_per_second", fields)
        self.assertNotIn("peak_tokens_per_second", fields)
        result = plan_capacity(
            model=MODELS["llama-3.1-8b"], hardware=HARDWARE["h200-sxm"], concurrent_requests=10
        )
        self.assertIsNone(result["throughput"]["final_accelerators"])
        self.assertTrue(any("厂商" in w or "实测" in w for w in result["warnings"]))

    def test_04_1000_users_not_1000_qps(self):
        result = calculate_concurrency(
            online_users=1000,
            requests_per_minute_per_user=3,
            avg_latency_s=10,
        )
        self.assertNotEqual(result.request_rate_qps, 1000.0)
        self.assertAlmostEqual(result.request_rate_qps, 50.0)

    def test_05_int4_model_not_int4_kv(self):
        model_int4_weight = calculate_weight_memory(DENSE_70B, "INT4")
        kv_bf16 = calculate_kv_cache(DENSE_70B, input_tokens=1024, output_tokens=0, concurrent_requests=1, dtype="BF16")
        kv_fp8 = calculate_kv_cache(DENSE_70B, input_tokens=1024, output_tokens=0, concurrent_requests=1, dtype="FP8")
        self.assertLess(model_int4_weight.total_gb, 40)
        self.assertEqual(kv_bf16.bytes_per_token, 2 * kv_fp8.bytes_per_token)
        self.assertNotEqual(kv_bf16.dtype, "INT4")

    def test_06_moe_active_not_stored_weights(self):
        model = {
            **DENSE_70B,
            "model_id": "test-moe",
            "architecture": "moe",
            "total_parameters": 235_000_000_000,
            "active_parameters": 22_000_000_000,
        }
        result = calculate_weight_memory(model, "BF16")
        self.assertEqual(result.total_bytes, 470_000_000_000)
        self.assertGreater(result.total_parameters, result.active_parameters)

    def test_07_multi_gpu_memory_not_any_model(self):
        result = plan_capacity(
            model=MODELS["llama-3.1-70b"],
            hardware=HARDWARE["h100-sxm"],
            concurrent_requests=1000,
            input_tokens=32768,
            output_tokens=4096,
            precision="BF16",
            kv_dtype="BF16",
        )
        memory = result["memory"]
        self.assertGreater(memory["memory_bound_accelerators"], 1)
        self.assertIsNone(result["throughput"]["final_accelerators"])
        self.assertTrue(any("TP/PP/EP" in w or "多卡切分" in w for w in result["warnings"]))
        self.assertTrue(any("框架" in w for w in result["warnings"]))

    def test_08_vendor_marketing_throughput_not_measured(self):
        result = select_engine(
            model=MODELS["llama-3.1-8b"],
            accelerator_id="h200-sxm",
            workload_type="high_concurrency",
            quantization="FP8",
            root=DATA_ROOT,
        )
        recommended = result.get("recommended") or {}
        breakdown = recommended.get("score_breakdown") or {}
        self.assertNotEqual(breakdown.get("performance"), 5)
        self.assertTrue(any("Benchmark" in warning for warning in result["warnings"]))
        self.assertIsNone(result.get("output_tokens_per_second"))

    def test_09_vllm_vendor_support_not_all_products(self):
        result = select_engine(
            model=MODELS["llama-3.1-8b"],
            accelerator_id="hygon-k200",
            workload_type="general_api",
            quantization="BF16",
            root=DATA_ROOT,
        )
        self.assertNotIn("vllm", accepted_ids(result))
        self.assertTrue(all(row.get("engine_id") != "vllm" for row in result["alternatives"]))

    def test_10_planned_release_not_current_procurement(self):
        candidates = select_accelerators(ACCELERATORS, production_ready=True)
        self.assertFalse(any(record.get("id") == "t-head-m890" for record in candidates))
        output = domestic_comparison(model=MODELS["llama-3.1-8b"], root=DATA_ROOT, platforms=["t-head-m890"])
        row = output["pllatforms"][0] if "pplatforms" in output else output["platforms"][0]
        self.assertFalse(row["production_ready"])
        self.assertFalse(row["production_ready_candidate"])


if __name__ == "__main__":
    unittest.main()
