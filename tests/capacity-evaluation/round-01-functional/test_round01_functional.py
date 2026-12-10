#!/usr/bin/env python3
"""Round 01 Functional Test：基础功能与计算准确性。

同时执行：
- 代码级独立公式校验
- 技能 CLI 级场景调用（场景 A-E）
"""

import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

from llm_capacity.model_memory import calculate_weight_memory  # noqa: E402
from llm_capacity.kv_cache import calculate_kv_cache  # noqa: E402
from llm_capacity.concurrency import calculate_concurrency  # noqa: E402
from llm_capacity.data import load_records, index_by  # noqa: E402
from llm_capacity.engine_selector import select_engine  # noqa: E402

DATA_ROOT = ROOT / "references/llm-capacity"
OUTPUT_DIR = ROOT / "tests/capacity-evaluation/reports/round-01-outputs"
MODELS = index_by(load_records(DATA_ROOT / "models/model-catalog.yaml", "models"), "model_id")
ENGINES = index_by(load_records(DATA_ROOT / "engines/engine-catalog.yaml", "engines"), "engine_id")


def run_cli(*args: str) -> dict:
    cmd = [sys.executable, str(ROOT / "scripts/llm_capacity_planner.py"), *args, "--format", "json"]
    completed = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=120)
    if completed.returncode != 0:
        raise AssertionError(f"CLI failed: {' '.join(cmd)}\n{completed.stdout}\n{completed.stderr}")
    return json.loads(completed.stdout)


class TestRound01Functional(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # ---------- REG / 基础公式 ----------
    def test_reg001_70b_bf16_weight(self):
        model = MODELS["llama-3.1-70b"]
        result = calculate_weight_memory(model, "BF16")
        self.assertEqual(result.total_bytes, 141_000_000_000)
        self.assertAlmostEqual(result.total_gb, 141.0, places=2)

    def test_reg002_gqa_kv_uses_kv_heads(self):
        result = calculate_kv_cache(
            MODELS["llama-3.1-70b"],
            input_tokens=4096,
            output_tokens=1024,
            concurrent_requests=50,
            dtype="BF16",
        )
        expected_per_token = 2 * 80 * 8 * 128 * 2
        self.assertEqual(result.bytes_per_token, expected_per_token)
        self.assertEqual(result.total_bytes, expected_per_token * 50 * 5120)

    def test_reg003_moe_total_vs_active(self):
        model = MODELS["deepseek-v4.1-flash-1017"]
        result = calculate_weight_memory(model, "GGUF_Q2_K_XL")
        self.assertEqual(result.weight_bytes, 335_046_543_360)
        self.assertEqual(result.active_parameters, 16_000_000_000)
        self.assertNotEqual(result.total_parameters, result.active_parameters)

    def test_reg004_1000_users_not_1000_qps(self):
        result = calculate_concurrency(
            online_users=1000,
            requests_per_minute_per_user=3,
            avg_latency_s=10,
        )
        self.assertAlmostEqual(result.request_rate_qps, 50.0)
        self.assertAlmostEqual(result.active_requests, 500.0)

    def test_reg005_32k_context_kv_bottleneck(self):
        short = calculate_kv_cache(MODELS["llama-3.1-70b"], input_tokens=4096, output_tokens=1024, concurrent_requests=10)
        long = calculate_kv_cache(MODELS["llama-3.1-70b"], input_tokens=32768, output_tokens=4096, concurrent_requests=10)
        self.assertEqual(long.total_bytes / short.total_bytes, 36864 / 5120)

    def test_reg006_weight_quant_not_kv_quant(self):
        model = MODELS["llama-3.1-70b"]
        int4 = calculate_weight_memory(model, "INT4")
        kv_bf16 = calculate_kv_cache(model, input_tokens=100, output_tokens=0, concurrent_requests=1, dtype="BF16")
        kv_fp8 = calculate_kv_cache(model, input_tokens=100, output_tokens=0, concurrent_requests=1, dtype="FP8")
        self.assertLess(int4.total_bytes, 40_000_000_000)
        self.assertEqual(kv_bf16.bytes_per_token, 2 * kv_fp8.bytes_per_token)

    # ---------- 场景 A ----------
    def test_scenario_a_70b_bf16_50_concurrency(self):
        output = run_cli(
            "plan", "--model", "llama-3.1-70b", "--hardware", "h200-sxm",
            "--requests", "50", "--input", "4096", "--output", "1024",
            "--precision", "BF16", "--kv-dtype", "BF16", "--per-node", "8",
        )
        (OUTPUT_DIR / "scenario-a.json").write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
        self.assertEqual(output["requirements"]["concurrent_requests"], 50)
        self.assertAlmostEqual(output["weights"]["total_gb"], 141.0, places=1)
        self.assertAlmostEqual(output["kv_cache"]["total_gb"], 83.886, places=2)
        self.assertIsNotNone(output["memory"]["memory_bound_accelerators"])
        self.assertIsNone(output["throughput"]["final_accelerators"])
        self.assertTrue(output["warnings"])

    # ---------- 场景 B ----------
    def test_scenario_b_quantization_overhead(self):
        model = MODELS["llama-3.1-70b"]
        int8 = calculate_weight_memory(model, "INT8")
        int4 = calculate_weight_memory(model, "INT4")
        (OUTPUT_DIR / "scenario-b.json").write_text(
            json.dumps({"INT8": int8.as_dict(), "INT4": int4.as_dict()}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        self.assertGreater(int8.overhead_bytes, 0)
        self.assertGreater(int4.overhead_bytes, 0)
        self.assertTrue(any("estimated" in note for note in int8.notes))
        self.assertTrue(any("estimated" in note for note in int4.notes))

    # ---------- 场景 C ----------
    def test_scenario_c_concurrency_ladder(self):
        ladder = [10, 50, 100, 200, 500, 1000]
        rows = []
        for concurrency in ladder:
            output = run_cli(
                "plan", "--model", "llama-3.1-70b", "--hardware", "h200-sxm",
                "--requests", str(concurrency), "--input", "4096", "--output", "1024",
                "--precision", "BF16", "--kv-dtype", "FP8",
            )
            rows.append(
                {
                    "concurrency": concurrency,
                    "kv_gb": output["kv_cache"]["total_gb"],
                    "memory_gb": output["memory"]["total_required_gb"],
                    "accelerators": output["memory"]["memory_bound_accelerators"],
                }
            )
        (OUTPUT_DIR / "scenario-c.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        self.assertEqual([row["concurrency"] for row in rows], ladder)
        self.assertTrue(all(rows[i]["kv_gb"] < rows[i + 1]["kv_gb"] for i in range(len(rows) - 1)))

    # ---------- 场景 D ----------
    def test_scenario_d_model_scales(self):
        specs = [
            (7_000_000_000, "dense", 16),
            (14_000_000_000, "dense", 16),
            (32_000_000_000, "dense", 16),
            (70_000_000_000, "dense", 16),
            (110_000_000_000, "dense", 16),
            (235_000_000_000, "moe", 16),
        ]
        rows = []
        for params, arch, bits in specs:
            model = {
                "model_id": f"synthetic-{params // 1_000_000_000}b",
                "architecture": arch,
                "attention_type": "gqa",
                "total_parameters": params,
                "active_parameters": 22_000_000_000 if arch == "moe" else None,
                "num_hidden_layers": 32,
                "num_key_value_heads": 8,
                "head_dim": 128,
                "confidence": "D",
            }
            result = calculate_weight_memory(model, "BF16" if bits == 16 else "FP16")
            rows.append({"model": model["model_id"], "architecture": arch, "weight_gb": result.total_gb})
        (OUTPUT_DIR / "scenario-d.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        self.assertEqual(len(rows), 6)
        self.assertAlmostEqual(rows[0]["weight_gb"], 14.0, places=1)
        self.assertAlmostEqual(rows[5]["weight_gb"], 470.0, places=1)

    # ---------- 场景 E ----------
    def test_scenario_e_engine_classification(self):
        self.assertEqual(ENGINES["vllm"]["engine_type"], "serving_runtime")
        self.assertEqual(ENGINES["ollama"]["engine_type"], "model_manager")
        self.assertEqual(ENGINES["triton-inference-server"]["engine_type"], "service_platform")
        self.assertEqual(ENGINES["transformers"]["engine_type"], "framework")
        self.assertEqual(ENGINES["tgi"]["lifecycle_status"], "archived")

        outputs = {}
        for accel, workload, quant in [
            ("h200-sxm", "general_api", "BF16"),
            ("h200-sxm", "agent", "BF16"),
            ("h200-sxm", "nvidia_high_throughput", "FP8"),
            ("cpu-generic", "local_prototype", "GGUF"),
            ("apple-silicon", "mac_local", "INT4"),
        ]:
            outputs[f"{accel}-{workload}"] = select_engine(
                model=MODELS["llama-3.1-8b"],
                accelerator_id=accel,
                workload_type=workload,
                quantization=quant,
                root=DATA_ROOT,
            )
        (OUTPUT_DIR / "scenario-e.json").write_text(
            json.dumps(outputs, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
        )
        self.assertIn(outputs["h200-sxm-general_api"]["recommended"]["engine_id"], {"vllm", "sglang"})
        self.assertEqual(outputs["h200-sxm-agent"]["recommended"]["engine_id"], "sglang")
        local_result = outputs["cpu-generic-local_prototype"]
        self.assertIn(local_result["recommended"]["engine_id"], {"ollama", "llama-cpp"})
        self.assertTrue(
            local_result["recommended"]["engine_id"] == "ollama"
            or any(alt["engine_id"] == "ollama" for alt in local_result["alternatives"])
        )
        self.assertEqual(outputs["apple-silicon-mac_local"]["recommended"]["engine_id"], "mlx-lm")


if __name__ == "__main__":
    unittest.main()
