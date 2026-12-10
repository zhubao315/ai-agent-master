#!/usr/bin/env python3
"""Round 02 Robustness Test：复杂场景、国产算力、兼容边界、异常输入、混合负载。"""

import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

from llm_capacity.data import load_records, index_by  # noqa: E402
from llm_capacity.accelerator_selector import select_accelerators  # noqa: E402
from llm_capacity.engine_selector import select_engine  # noqa: E402
from llm_capacity.requirement_validator import validate_request  # noqa: E402
from llm_capacity.concurrency import calculate_mixed_workload  # noqa: E402
from llm_capacity.kv_cache import calculate_kv_cache, UnsupportedAttention  # noqa: E402
from llm_capacity.planner import plan_capacity  # noqa: E402

DATA_ROOT = ROOT / "references/llm-capacity"
OUTPUT_DIR = ROOT / "tests/capacity-evaluation/reports/round-02-outputs"
MODELS = index_by(load_records(DATA_ROOT / "models/model-catalog.yaml", "models"), "model_id")
HARDWARE = index_by(load_records(DATA_ROOT / "hardware/hardware-catalog.yaml", "hardware"), "accelerator_id")
ACCELERATORS = load_records(DATA_ROOT / "hardware/accelerator-catalog.yaml", "accelerators")
ENGINES = index_by(load_records(DATA_ROOT / "engines/engine-catalog.yaml", "engines"), "engine_id")
COMPAT = load_records(DATA_ROOT / "compatibility/compatibility-matrix.yaml", "compatibility")


def run_cli(*args: str) -> dict:
    cmd = [sys.executable, str(ROOT / "scripts/llm_capacity_planner.py"), *args, "--format", "json"]
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        raise AssertionError(f"CLI failed: {' '.join(cmd)}\n{result.stdout}\n{result.stderr}")
    return json.loads(result.stdout)


class TestRound02Robustness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    def _save(self, name: str, payload: dict):
        (OUTPUT_DIR / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    # 1. 国产算力覆盖与分层
    def test_domestic_vendor_coverage(self):
        vendors = {str(r.get("vendor", "")).lower() for r in ACCELERATORS}
        required = {
            "huawei", "cambricon", "kunlunxin", "t-head", "hygon", "metax",
            "moore threads", "biren", "enflame", "iluvatar corex", "sophgo",
            "jingjia micro", "rockchip", "loongson", "phytium", "东方算芯", "曲速科技",
        }
        missing = {v for v in required if v not in vendors and v.title() not in {x.title() for x in vendors}}
        self.assertEqual(missing, set())

    def test_device_type_layers(self):
        types = {r.get("device_type") for r in ACCELERATORS}
        for expected in {"accelerator", "board", "server", "supernode", "cpu_host", "edge_npu", "system"}:
            self.assertIn(expected, types)
        candidates = select_accelerators(ACCELERATORS, workload="inference", production_ready=True)
        self.assertFalse(any(r.get("device_type") == "cpu_host" for r in candidates))

    # 2. 国产组合测试
    def test_domestic_combinations(self):
        combos = [
            ("ascend-910c", "ascend_production", "BF16", {"mindie", "vllm-ascend"}),
            ("ascend-910c", "ascend_vllm_compat", "BF16", {"vllm-ascend", "mindie"}),
            ("ascend-910c", "ascend_agent", "BF16", {"sglang-ascend", "mindie"}),
            ("ascend-950pr", "ascend_agent", "FP8", {"sglang-ascend"}),
            ("ascend-950dt", "ascend_production", "BF16", {"mindie"}),
            ("cambricon-mlu370", "cambricon_native", "INT8", {"magicmind"}),
            ("hygon-k200", "hygon_native", "BF16", set()),  # 兼容状态 unknown，硬门槛淘汰
            ("moore-s5000", "moore_threads_native", "BF16", {"musa"}),
            ("sophgo-bm1690", "sophgo_native", "INT8", {"sophon-sdk"}),
            ("t-head-m890", "general_api", "BF16", set()),
            ("biren-br166", "general_api", "BF16", set()),
            ("enflame-l600", "general_api", "BF16", set()),
            ("iluvatar-tiangai", "general_api", "BF16", set()),
        ]
        rows = []
        for accel, workload, quant, expected in combos:
            result = select_engine(
                model=MODELS["llama-3.1-8b"],
                accelerator_id=accel,
                workload_type=workload,
                quantization=quant,
                root=DATA_ROOT,
            )
            recommended = result["recommended"]["engine_id"] if result["recommended"] else None
            rows.append(
                {
                    "accelerator": accel,
                    "workload": workload,
                    "quantization": quant,
                    "recommended": recommended,
                    "hardgate": result["hardgate"],
                    "rejected_count": len(result["rejected"]),
                }
            )
            if expected:
                self.assertIn(recommended, expected)
            else:
                self.assertIsNone(recommended)
                self.assertIn(result["hardgate"], {"compatibility_unknown", "all_rejected"})
        self._save("domestic-combinations.json", {"rows": rows})
        self.assertEqual(len(rows), 13)

    # 3. 兼容压力
    def test_compatibility_states_and_versions(self):
        states = {r.get("status") for r in COMPAT}
        self.assertTrue({"official_supported", "vendor_supported", "community_supported", "unsupported", "unknown"} <= states)
        ascend_sglang = next(
            r for r in COMPAT if r["accelerator_id"] == "ascend-910c" and r["engine_id"] == "sglang-ascend"
        )
        self.assertIn("CANN", str(ascend_sglang["runtime_version"]))
        self.assertIn("算子", str(ascend_sglang.get("feature_support", "")))
        tgi = next(r for r in COMPAT if r["accelerator_id"] == "h200-sxm" and r["engine_id"] == "tgi")
        self.assertEqual(tgi["status"], "unsupported")

    # 4. 复杂模型
    def test_complex_model_types(self):
        for model_id in ["bge-m3", "bge-reranker-v2-m3", "whisper-large-v3", "qwen2.5-vl-7b"]:
            model = MODELS[model_id]
            self.assertIn("model_type", model)
            with self.assertRaises(UnsupportedAttention):
                calculate_kv_cache(model, input_tokens=100, output_tokens=0, concurrent_requests=1)
        self.assertEqual(MODELS["deepseek-v4.1-flash-1017"]["active_parameters"], 16_000_000_000)

    # 5. 异常输入 A-J
    def test_abnormal_inputs(self):
        cases = {}
        cases["A"] = validate_request(model_id="llama-3.1-70b")
        self.assertIn("concurrency", " ".join(cases["A"]["missing"]))

        cases["B"] = validate_request(model_id="llama-3.1-70b", concurrency=100)
        self.assertIn("input_tokens", cases["B"]["missing"])

        cases["C"] = validate_request(model_id="llama-3.1-70b", online_users=1000)
        self.assertIn("requests_per_minute_per_user", cases["C"]["missing"])

        cases["D"] = validate_request(
            model_id="llama-3.1-70b", accelerator_id="not-a-real-card", hardware_catalog=[]
        )
        self.assertTrue(any("不在硬件数据库" in item for item in cases["D"]["conflicts"]))

        cases["E"] = validate_request(
            model_id="llama-3.1-70b", accelerator_id="h200-sxm", user_memory_gb=40,
            hardware_record=HARDWARE["h200-sxm"],
        )
        self.assertTrue(cases["E"]["conflicts"])

        insufficient = plan_capacity(
            model=MODELS["llama-3.1-70b"], hardware=HARDWARE["h100-sxm"],
            concurrent_requests=1000, input_tokens=32768, output_tokens=4096,
            precision="BF16", kv_dtype="BF16",
        )
        cases["F"] = {"memory_bound": insufficient["memory"]["memory_bound_accelerators"], "warnings": insufficient["warnings"]}
        self.assertTrue(any("单卡可用" in warning for warning in insufficient["warnings"]))

        cases["G"] = select_engine(
            model=MODELS["llama-3.1-8b"], accelerator_id="ascend-910c",
            workload_type="nvidia_high_throughput", quantization="BF16", root=DATA_ROOT,
        )
        accepted = {item["engine_id"] for item in ([cases["G"]["recommended"]] if cases["G"]["recommended"] else []) + cases["G"]["alternatives"]}
        self.assertNotIn("tensorrt-llm", accepted)

        cases["H"] = validate_request(
            model_id="llama-3.1-70b", concurrency=500, latency_sla="极低延迟", budget=0,
        )
        self.assertTrue(cases["H"]["unreasonable"])

        cases["I"] = validate_request(model_id="llama-3.1-70b", concurrency=50, input_tokens=4096, output_tokens=1024)
        self.assertTrue(any("预算" in note for note in cases["I"]["assumptions"]))

        cases["J"] = validate_request(model_id="llama-3.1-70b", concurrency=50, input_tokens=4096, output_tokens=1024)
        self.assertTrue(any("服务器数量" in note for note in cases["J"]["assumptions"]))

        self._save("abnormal-inputs.json", cases)

    # 6. 真实负载模式
    def test_load_patterns(self):
        patterns = {
            "short": {"share": 0.5, "input_tokens": 512, "output_tokens": 128},
            "normal": {"share": 0.3, "input_tokens": 2048, "output_tokens": 512},
            "long": {"share": 0.15, "input_tokens": 8192, "output_tokens": 2048},
            "agent": {"share": 0.05, "input_tokens": 32768, "output_tokens": 4096},
        }
        rows = []
        for concurrency in [10, 50, 100, 200, 500, 1000]:
            result = calculate_mixed_workload(
                [{"name": k, **v} for k, v in patterns.items()], concurrency=concurrency
            )
            rows.append(
                {
                    "concurrency": concurrency,
                    "avg_input": result["avg_input_tokens"],
                    "avg_output": result["avg_output_tokens"],
                    "output_tps": result["output_token_rate"],
                }
            )
        self._save("load-patterns.json", {"rows": rows})
        self.assertEqual([r["concurrency"] for r in rows], [10, 50, 100, 200, 500, 1000])
        self.assertAlmostEqual(rows[0]["avg_input"], 0.5 * 512 + 0.3 * 2048 + 0.15 * 8192 + 0.05 * 32768)

    # 7. 引擎专项分类
    def test_engine_specialization(self):
        self.assertIn("PagedAttention", ENGINES["vllm"]["core_features"])
        self.assertIn("RadixAttention", ENGINES["sglang"]["core_features"])
        self.assertIn("Kernel Fusion", ENGINES["tensorrt-llm"]["core_features"])
        self.assertIn("TurboMind", ENGINES["lmdeploy"]["core_features"])
        self.assertIn("MindIE Motor", ENGINES["mindie"]["core_features"])
        self.assertIn("GGUF", ENGINES["llama-cpp"]["core_features"])
        self.assertIn("Unified Memory", " ".join(ENGINES["mlx-lm"]["core_features"]))
        self.assertEqual(ENGINES["triton-inference-server"]["engine_type"], "service_platform")
        self.assertEqual(ENGINES["ollama"]["engine_type"], "model_manager")

    # 8. 技能级 CLI 调用
    def test_cli_requirements_and_mixed(self):
        req = run_cli("requirements", "--model", "llama-3.1-70b", "--users", "1000")
        self.assertIn("requests_per_minute_per_user", req["missing"])
        mixed = run_cli(
            "mixed-workload", "--concurrency", "100",
            "--entry", "short:0.5:512:128", "--entry", "long:0.5:8192:2048",
        )
        self.assertEqual(mixed["avg_input_tokens"], 4352.0)
        self._save("cli-smoke.json", {"requirements": req, "mixed": mixed})


if __name__ == "__main__":
    unittest.main()
