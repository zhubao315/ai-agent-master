#!/usr/bin/env python3
"""推理引擎智能选型测试。"""

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from llm_capacity.data import load_records, index_by  # noqa: E402
from llm_capacity.engine_selector import select_engine  # noqa: E402

DATA_ROOT = ROOT / "references/llm-capacity"


class TestEngineSelector(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        models = load_records(DATA_ROOT / "models/model-catalog.yaml", "models")
        cls.models = index_by(models, "model_id")

    def test_h200_general_api(self):
        result = select_engine(
            model=self.models["llama-3.1-8b"],
            accelerator_id="h200-sxm",
            workload_type="general_api",
            quantization="BF16",
            root=DATA_ROOT,
        )
        self.assertEqual(result["hardgate"], "passed")
        self.assertIn(result["recommended"]["engine_id"], {"vllm", "sglang"})

    def test_ascend_agent_prefers_sglang_ascend(self):
        result = select_engine(
            model=self.models["deepseek-v4.1-flash-1017"],
            accelerator_id="ascend-910c",
            workload_type="agent",
            quantization="BF16",
            root=DATA_ROOT,
        )
        self.assertEqual(result["recommended"]["engine_id"], "sglang-ascend")
        self.assertTrue(any("版本表" in warning or "算子" in warning for warning in result["warnings"]))

    def test_archived_tgi_is_rejected(self):
        result = select_engine(
            model=self.models["llama-3.1-8b"],
            accelerator_id="h200-sxm",
            workload_type="general_api",
            quantization="BF16",
            root=DATA_ROOT,
        )
        rejected_ids = {item["engine_id"] for item in result["rejected"]}
        self.assertIn("tgi", rejected_ids)

    def test_unsupported_quantization_all_rejected(self):
        result = select_engine(
            model=self.models["llama-3.1-8b"],
            accelerator_id="h200-sxm",
            workload_type="general_api",
            quantization="NOT_A_FORMAT",
            root=DATA_ROOT,
        )
        self.assertIsNone(result["recommended"])
        self.assertEqual(result["hardgate"], "all_rejected")

    def test_unknown_accelerator_hard_gate(self):
        result = select_engine(
            model=self.models["llama-3.1-8b"],
            accelerator_id="not-in-catalog",
            workload_type="general_api",
            quantization="BF16",
            root=DATA_ROOT,
        )
        self.assertIsNone(result["recommended"])
        self.assertEqual(result["hardgate"], "compatibility_unknown")

    def test_hybrid_model_warning(self):
        result = select_engine(
            model=self.models["qwen4-35b-a3b-ud-q4_k_xl"],
            accelerator_id="h200-sxm",
            workload_type="general_api",
            quantization="FP8",
            root=DATA_ROOT,
        )
        self.assertTrue(any("注意力结构" in warning for warning in result["warnings"]))


if __name__ == "__main__":
    unittest.main()
