#!/usr/bin/env python3
"""Round 03 Production Acceptance：企业级生产验收与算力决策。"""

import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

from llm_capacity.data import index_by, load_records  # noqa: E402
from llm_capacity.production_planner import (  # noqa: E402
    build_production_assessment,
    calculate_cost,
    domestic_comparison,
    plan_enterprise_multi_model,
    plan_test_and_production,
    render_mermaid_topology,
)
from llm_capacity.data_governance import check_data_governance, compare_records, generate_update_report  # noqa: E402

DATA_ROOT = ROOT / "references/llm-capacity"
OUTPUT_DIR = ROOT / "tests/capacity-evaluation/reports/round-03-outputs"
MODELS = index_by(load_records(DATA_ROOT / "models/model-catalog.yaml", "models"), "model_id")
HARDWARE = index_by(load_records(DATA_ROOT / "hardware/hardware-catalog.yaml", "hardware"), "accelerator_id")


def run_cli(*args: str) -> dict:
    cmd = [sys.executable, str(ROOT / "scripts/llm_capacity_planner.py"), *args, "--format", "json"]
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        raise AssertionError(f"CLI failed: {' '.join(cmd)}\n{result.stdout}\n{result.stderr}")
    return json.loads(result.stdout)


class TestRound03Production(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    def _save(self, name: str, payload: dict):
        (OUTPUT_DIR / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    # ---------- Scenario A ----------
    def test_scenario_a_50_70b_enterprise_production(self):
        output = run_cli(
            "production-assessment", "--model", "llama-3.1-70b", "--hardware", "h200-sxm",
            "--requests", "50", "--input", "4096", "--output", "1024",
            "--precision", "BF16", "--kv-dtype", "FP8", "--framework", "vLLM", "--per-node", "8",
        )
        self._save("scenario-a.json", output)
        baseline = output["tiers"]["baseline"]
        self.assertEqual(output["framework"], "vLLM")
        self.assertIn("conservative", output["tiers"])
        self.assertIn("aggressive", output["tiers"])
        self.assertIn("fp8_or_int8_alternative", output)
        self.assertEqual(baseline["accelerators_per_node"], 8)
        self.assertGreaterEqual(baseline["accelerator_count"], 1)
        self.assertGreaterEqual(baseline["node_count"], 1)
        self.assertEqual(baseline["node_count_node_level_nplus1"], baseline["node_count"] * 2)
        self.assertNotIn("缺少 accelerators_per_node，无法计算服务器节点数", baseline["sla_risks"])
        self.assertIn("tensor_parallel", baseline)
        self.assertIn("pipeline_parallel", baseline)
        self.assertIn("data_parallel", baseline)
        self.assertIn("memory", baseline)
        self.assertIn("kv_cache", baseline)
        self.assertIn("network", baseline)
        self.assertIn("storage", baseline)
        self.assertIn("bom", baseline)
        self.assertIn("sla_risks", baseline)
        self.assertIn("topology_mermaid", baseline)
        self.assertIn("procurement", output)
        self.assertTrue(output["high_availability"] if "high_availability" in output else baseline["high_availability"])
        self.assertTrue(any("OpenAI-compatible" in item for item in baseline["high_availability"]))
        self.assertIsNone(output["procurement"]["capex"])
        self.assertTrue(output["assumptions"]["requires_explicit_arrival_rate"])

    def test_scenario_a_openai_high_availability_and_ops(self):
        output = build_production_assessment(
            model=MODELS["llama-3.1-70b"], hardware=HARDWARE["h200-sxm"],
            concurrent_requests=50, input_tokens=4096, output_tokens=1024, precision="BF16", kv_dtype="FP8",
        )
        baseline = output["tiers"]["baseline"]
        self.assertTrue(any("monitoring" in item for item in baseline["high_availability"]))
        self.assertTrue(any("logs" in item for item in baseline["high_availability"]))
        self.assertTrue(any("故障恢复" in item or "recovery" in item.lower() for item in baseline["high_availability"]))

    # ---------- Scenario B ----------
    def test_scenario_b_multi_model_shared_cluster(self):
        sidecar_memory = 2
        entries = [
            {"model": MODELS["llama-3.1-70b"], "concurrent_requests": 10, "precision": "BF16", "kv_dtype": "FP8"},
            {"model": {**MODELS["qwen2.5-7b"], "model_id": "qwen3-32b", "total_parameters": 32_000_000_000}, "concurrent_requests": 10, "precision": "BF16", "kv_dtype": "FP8"},
            {"model": {**MODELS["qwen2.5-7b"], "model_id": "qwen3-14b", "total_parameters": 14_000_000_000}, "concurrent_requests": 10, "precision": "BF16", "kv_dtype": "FP8"},
            {"model": {**MODELS["qwen2.5-7b"], "model_id": "qwen3-7b-fast", "total_parameters": 7_000_000_000}, "concurrent_requests": 10, "precision": "BF16", "kv_dtype": "FP8"},
            {"model": MODELS["bge-m3"], "memory_gb": sidecar_memory},
            {"model": MODELS["bge-reranker-v2-m3"], "memory_gb": sidecar_memory},
            {"model": MODELS["llama-3.1-8b"], "concurrent_requests": 5, "precision": "BF16", "kv_dtype": "FP8"},
        ]
        output = plan_enterprise_multi_model(entries, hardware=HARDWARE["h200-sxm"], accelerators_per_node=8, safety_fraction=0.2)
        self._save("scenario-b.json", output)
        ids = {row["model_id"] for row in output["models"]}
        self.assertIn("llama-3.1-70b", ids)
        self.assertIn("qwen3-32b", ids)
        self.assertIn("qwen3-14b", ids)
        self.assertIn("qwen3-7b-fast", ids)
        self.assertIn("bge-m3", ids)
        self.assertIn("bge-reranker-v2-m3", ids)
        self.assertTrue(any("Agent" in note for note in output["warnings"]))
        self.assertTrue(output["resource_isolation"])
        self.assertTrue(output["scheduling"])
        self.assertTrue(any("fragmentation" in note.lower() or "碎片" in note for note in output["memory_fragmentation"]))
        self.assertTrue(any("Prefix Cache" in note for note in output["scheduling"]))
        self.assertTrue(output["elastic_scaling"])

    # ---------- Scenario C ----------
    def test_scenario_c_domestic_replacement_comparison(self):
        output = run_cli("domestic-comparison", "--model", "llama-3.1-70b", "--format", "json") if False else domestic_comparison(
            model=MODELS["llama-3.1-70b"], root=DATA_ROOT,
            platforms=[
                "h200-sxm", "ascend-910c", "kunlunxin-p800", "cambricon-mlu370",
                "hygon-k200", "metax-c500", "moore-s5000",
            ],
        )
        self._save("scenario-c.json", output)
        platforms = {row["platform"] for row in output["platforms"]}
        self.assertEqual(
            platforms,
            {"h200-sxm", "ascend-910c", "kunlunxin-p800", "cambricon-mlu370", "hygon-k200", "metax-c500", "moore-s5000"},
        )
        required = {
            "recommended_engine", "compatibility_status", "model_adaptation", "software_maturity",
            "deployment_complexity", "ops_requirements", "extensibility", "migration_cost", "risks", "production_ready",
        }
        for row in output["platforms"]:
            self.assertTrue(required <= set(row), row["platform"])
            if row["platform"] != "h200-sxm":
                self.assertTrue(row["requires_real_machine_validation"])
        h200 = next(row for row in output["platforms"] if row["platform"] == "h200-sxm")
        self.assertTrue(h200["production_ready_candidate"])
        self.assertFalse(h200["production_ready"])  # no real_machine_verified evidence
        self.assertFalse(all(row["production_ready"] for row in output["platforms"]))
        for row in output["platforms"]:
            if row["confidence"] == "D":
                self.assertFalse(row["production_ready"] or row["production_ready_candidate"])

    # ---------- Scenario D ----------
    def test_scenario_d_test_and_production_separation(self):
        output = run_cli(
            "test-prod", "--model", "llama-3.1-70b", "--hardware", "h200-sxm",
            "--production-requests", "50", "--test-requests", "10",
            "--input", "4096", "--output", "1024", "--precision", "BF16", "--kv-dtype", "FP8", "--per-node", "8",
        )
        self._save("scenario-d.json", output)
        self.assertTrue(output["test_environment"]["purposes"])
        self.assertTrue(output["production"]["purposes"])
        self.assertIn("baseline", output["test_environment"])
        self.assertIn("peak", output["test_environment"])
        self.assertIn("baseline", output["production"])
        self.assertIn("peak", output["production"])
        self.assertIn("nvme_gb", output["test_environment"])
        self.assertIn("nvme_gb", output["production"])
        self.assertIn("network", output["test_environment"])
        self.assertIn("network", output["production"])
        self.assertTrue(output["not_double_counted"])
        self.assertIn("测试空闲资源不能计入生产可用容量", output["resource_reuse"][0])

    # ---------- Scenario E ----------
    def test_scenario_e_cost_investment(self):
        empty = run_cli("cost", "--accelerators", "6", "--format", "json") if False else calculate_cost(accelerator_count=6)
        self._save("scenario-e-empty-cost.json", empty)
        self.assertIsNone(empty["capex"])
        self.assertIsNone(empty["tco_3y"])
        self.assertEqual(empty["status"], "no_price_data")

        complete = calculate_cost(
            accelerator_count=6,
            accelerator_unit_price_usd=30_000,
            server_count=1,
            server_price_usd=50_000,
            network_price_usd=20_000,
            storage_price_usd=30_000,
            rack_price_usd=5_000,
            cooling_price_usd=10_000,
            software_license_usd=0,
            software_maintenance_per_year_usd=12_000,
            annual_opex_usd=50_000,
            accelerator_power_watts=700,
            electricity_usd_per_kwh=0.12,
            pue=1.4,
            annual_output_tokens_m=1_000,
            annual_requests=1_000_000,
            utilization=0.6,
        )
        self._save("scenario-e-complete-cost.json", complete)
        expected_capex = 6 * 30_000 + 50_000 + 20_000 + 30_000 + 5_000 + 10_000 + 0
        self.assertEqual(complete["capex"], expected_capex)
        self.assertGreater(complete["annual_power_cost"], 0)
        self.assertGreater(complete["tco_3y"], complete["capex"])
        self.assertIsNotNone(complete["cost_per_million_output_tokens"])
        self.assertIsNotNone(complete["cost_per_request"])
        self.assertIsNotNone(complete["idle_waste_3y"])
        self.assertIsNotNone(complete["cost_range_3y"])
        self.assertGreater(len(complete["price_variables"]), 5)
        self.assertIn("sensitivity", complete)

    # ---------- Scenario F ----------
    def test_scenario_f_benchmark_reproducibility(self):
        output = run_cli("benchmark-plan", "--format", "json")
        self._save("scenario-f-benchmark.json", output)
        required = {
            "benchmark_id", "model_id", "model_revision", "accelerator_id", "accelerator_count",
            "engine", "engine_version", "runtime_version", "quantization",
        }
        # benchmark-template 是模板；字段在 schema_note.required_fields；已测试真实输出模板结构
        schema = output["schema_note"]["required_fields"]
        self.assertTrue(required <= set(schema))
        metric_names = {metric.rstrip("_P50").rstrip("_P95") for metric in output["metrics"]}
        self.assertIn("TTFT_P50", output["metrics"])
        self.assertIn("TTFT_P95", output["metrics"])
        self.assertIn("TPOT_P50", output["metrics"])
        self.assertIn("TPOT_P95", output["metrics"])
        self.assertIn("E2E_P95", output["metrics"])
        self.assertIn("input_tokens_per_second", output["metrics"])
        self.assertIn("output_tokens_per_second", output["metrics"])
        self.assertIn("KV_cache_usage", output["metrics"])
        self.assertIn("power_consumption", output["metrics"])
        self.assertIn(50, output["concurrency_ladder"])
        self.assertIn(100, output["concurrency_ladder"])
        self.assertIn(500, output["concurrency_ladder"])
        self.assertIn(1000, output["concurrency_ladder"])
        self.assertTrue(output["reporting_rules"])

    # ---------- Data governance ----------
    def test_data_governance_and_update_report(self):
        output = check_data_governance(DATA_ROOT, max_days=30)
        self._save("data-governance.json", output)
        self.assertEqual(output["errors"], [])
        self.assertTrue(output["counts"]["accelerators"] >= 50)
        self.assertTrue(output["warnings"])
        self.assertIn("stale_records", output)
        self.assertTrue(output["version_history"]["note"])

        from datetime import date
        from llm_capacity.data import check_stale_records

        stale = check_stale_records(
            [{"id": "old", "last_verified": "2020-01-01"}],
            reference_date=date(2026, 12, 10),
            max_days=30,
        )
        self.assertTrue(stale)

        before = [{"id": "x", "memory": 80, "confidence": "D"}]
        after = [{"id": "x", "memory": 141, "confidence": "A"}, {"id": "y", "memory": 80}]
        diff = compare_records(before, after, "id")
        self.assertEqual(diff["added"], ["y"])
        self.assertTrue(any(item["id"] == "x" for item in diff["changed"]))
        report = generate_update_report(before, after, "id")
        self.assertIn("# Data Update Report", report)
        self.assertIn("人工审核", report)

    # ---------- Topology / format ----------
    def test_topology_mermaid_and_output_formats(self):
        diagram = render_mermaid_topology(1, 8)
        self.assertIn("graph TD", diagram)
        self.assertIn("GPU/NPU 8", diagram)
        self.assertIn("Load Balancer", diagram)
        self._save("topology.json", {"mermaid": diagram})

        cmd = [sys.executable, str(ROOT / "scripts/llm_capacity_planner.py"), "production-assessment", "--model", "llama-3.1-8b", "--hardware", "h100-sxm", "--requests", "10"]
        for fmt in ["json", "yaml", "markdown"]:
            result = subprocess.run([*cmd, "--format", fmt], cwd=ROOT, capture_output=True, text=True, timeout=120)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(result.stdout.strip())


if __name__ == "__main__":
    unittest.main()
