"""命令行入口：python3 scripts/llm_capacity_planner.py <command>。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .concurrency import calculate_concurrency, calculate_mixed_workload
from .requirement_validator import validate_request
from .production_planner import build_production_assessment, calculate_cost, domestic_comparison, plan_test_and_production
from .data_governance import check_data_governance
from .data import DataError, index_by, load_records, load_yaml, validate_data_root, validate_ecosystem_data
from .engine_selector import select_engine
from .accelerator_selector import select_accelerators
from .kv_cache import calculate_kv_cache
from .model_memory import calculate_weight_memory
from .planner import plan_capacity

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_ROOT = REPO_ROOT / "references" / "llm-capacity"


def _emit(payload: dict[str, Any], fmt: str) -> None:
    if fmt == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    if fmt == "yaml":
        try:
            import yaml
        except ImportError as exc:  # pragma: no cover
            raise DataError("YAML 输出需要 PyYAML") from exc
        print(yaml.safe_dump(payload, allow_unicode=True, sort_keys=False))
        return
    if fmt == "markdown":
        print("```yaml")
        try:
            import yaml
        except ImportError:  # pragma: no cover
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(yaml.safe_dump(payload, allow_unicode=True, sort_keys=False), end="")
        print("```")
        return
    raise ValueError(f"未知格式 {fmt}")


def _catalogs(root: Path) -> tuple[dict, dict]:
    models = load_records(root / "models" / "model-catalog.yaml", "models")
    hardware = load_records(root / "hardware" / "hardware-catalog.yaml", "hardware")
    return index_by(models, "model_id"), index_by(hardware, "accelerator_id")


def _add_format(sp: argparse.ArgumentParser) -> None:
    sp.add_argument("--format", choices=["json", "yaml", "markdown"], dest="sub_format", default=None)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="llm-capacity-planner", description="本地大模型容量评估（确定性计算内核）")
    parser.add_argument("--data-root", default=str(DEFAULT_DATA_ROOT), help="references/llm-capacity 路径")
    parser.add_argument("--format", choices=["json", "yaml", "markdown"], default="json")
    sub = parser.add_subparsers(dest="command", required=True)

    _add_format(sub.add_parser("models", help="列出已登记模型"))
    _add_format(sub.add_parser("hardware", help="列出已登记加速器"))

    p_memory = sub.add_parser("memory", help="计算模型权重显存")
    _add_format(p_memory)
    p_memory.add_argument("--model", required=True)
    p_memory.add_argument("--precision", default="BF16")

    p_kv = sub.add_parser("kv", help="计算 KV Cache")
    _add_format(p_kv)
    p_kv.add_argument("--model", required=True)
    p_kv.add_argument("--input", type=int, default=4096)
    p_kv.add_argument("--output", type=int, default=1024)
    p_kv.add_argument("--requests", type=int, required=True)
    p_kv.add_argument("--dtype", default="BF16")
    p_kv.add_argument("--prefix", type=int, default=0)

    p_conc = sub.add_parser("concurrency", help="在线用户 -> QPS/在途请求")
    _add_format(p_conc)
    p_conc.add_argument("--users", type=int, required=True)
    p_conc.add_argument("--rpm", type=float, required=True, help="每用户每分钟请求数")
    p_conc.add_argument("--latency", type=float, help="平均端到端延迟秒")
    p_conc.add_argument("--share", type=float, default=1.0)
    p_conc.add_argument("--calls", type=float, default=1.0)
    p_conc.add_argument("--retry", type=float, default=0.0)
    p_conc.add_argument("--input", type=int, default=4096)
    p_conc.add_argument("--output", type=int, default=1024)

    p_plan = sub.add_parser("plan", help="生成容量方案")
    _add_format(p_plan)
    p_plan.add_argument("--model", required=True)
    p_plan.add_argument("--hardware", required=True)
    p_plan.add_argument("--precision", default="BF16")
    p_plan.add_argument("--kv-dtype", default="BF16")
    p_plan.add_argument("--input", type=int, default=4096)
    p_plan.add_argument("--output", type=int, default=1024)
    p_plan.add_argument("--requests", type=int, help="同时活跃请求数")
    p_plan.add_argument("--users", type=int)
    p_plan.add_argument("--rpm", type=float)
    p_plan.add_argument("--latency", type=float)
    p_plan.add_argument("--share", type=float, default=1.0)
    p_plan.add_argument("--calls", type=float, default=1.0)
    p_plan.add_argument("--retry", type=float, default=0.0)
    p_plan.add_argument("--prefix", type=int, default=0)
    p_plan.add_argument("--runtime-overhead", type=float, default=0.10)
    p_plan.add_argument("--safety", type=float, default=0.10)
    p_plan.add_argument("--per-node", type=int)
    p_plan.add_argument("--decode-tps-per-accelerator", type=float)
    p_plan.add_argument("--prefill-tps-per-accelerator", type=float)

    _add_format(sub.add_parser("validate-data", help="模型/硬件/框架数据校验"))
    _add_format(sub.add_parser("validate-ecosystem", help="V1.2 生态数据库校验"))

    p_acc = sub.add_parser("accelerators", help="列出国产/进口加速器候选")
    _add_format(p_acc)
    p_acc.add_argument("--workload")
    p_acc.add_argument("--vendor")
    p_acc.add_argument("--production-ready", action="store_true")

    p_eng = sub.add_parser("engines", help="列出推理引擎")
    _add_format(p_eng)

    p_compat = sub.add_parser("compatibility", help="查询某加速器的兼容引擎")
    _add_format(p_compat)
    p_compat.add_argument("--accelerator", required=True)

    p_select = sub.add_parser("select-engine", help="智能推理引擎选型")
    _add_format(p_select)
    p_select.add_argument("--model", required=True)
    p_select.add_argument("--accelerator", required=True)
    p_select.add_argument("--workload", default="general_api")
    p_select.add_argument("--quantization", default="BF16")

    p_req = sub.add_parser("requirements", help="校验需求完整性并生成澄清问题")
    _add_format(p_req)
    p_req.add_argument("--model")
    p_req.add_argument("--accelerator")
    p_req.add_argument("--concurrency", type=int)
    p_req.add_argument("--users", type=int)
    p_req.add_argument("--rpm", type=float)
    p_req.add_argument("--input", type=int)
    p_req.add_argument("--output", type=int)
    p_req.add_argument("--precision")
    p_req.add_argument("--latency-sla")
    p_req.add_argument("--budget", type=float)
    p_req.add_argument("--servers", type=int)
    p_req.add_argument("--user-memory-gb", type=float)

    p_prod = sub.add_parser("production-assessment", help="Round 03 企业级生产评估")
    _add_format(p_prod)
    p_prod.add_argument("--model", required=True)
    p_prod.add_argument("--hardware", required=True)
    p_prod.add_argument("--requests", type=int, default=50)
    p_prod.add_argument("--input", type=int, default=4096)
    p_prod.add_argument("--output", type=int, default=1024)
    p_prod.add_argument("--precision", default="BF16")
    p_prod.add_argument("--kv-dtype", default="FP8")
    p_prod.add_argument("--per-node", type=int, default=8)
    p_prod.add_argument("--framework", default="vLLM")

    p_tp = sub.add_parser("test-prod", help="测试环境与生产环境分离规划")
    _add_format(p_tp)
    p_tp.add_argument("--model", required=True)
    p_tp.add_argument("--hardware", required=True)
    p_tp.add_argument("--production-requests", type=int, default=50)
    p_tp.add_argument("--test-requests", type=int)
    p_tp.add_argument("--input", type=int, default=4096)
    p_tp.add_argument("--output", type=int, default=1024)
    p_tp.add_argument("--precision", default="BF16")
    p_tp.add_argument("--kv-dtype", default="FP8")
    p_tp.add_argument("--per-node", type=int, default=8)

    p_dom = sub.add_parser("domestic-comparison", help="国产算力替代对比")
    _add_format(p_dom)
    p_dom.add_argument("--model", required=True)
    p_dom.add_argument("--platforms", help="逗号分隔 accelerator_id")

    p_cost = sub.add_parser("cost", help="参数化 CAPEX/OPEX/TCO 成本估算")
    _add_format(p_cost)
    p_cost.add_argument("--accelerators", type=int, required=True)
    p_cost.add_argument("--accelerator-price", type=float)
    p_cost.add_argument("--server-count", type=int)
    p_cost.add_argument("--server-price", type=float)
    p_cost.add_argument("--network-price", type=float)
    p_cost.add_argument("--storage-price", type=float)
    p_cost.add_argument("--rack-price", type=float)
    p_cost.add_argument("--cooling-price", type=float)
    p_cost.add_argument("--software-license", type=float)
    p_cost.add_argument("--software-maintenance", type=float)
    p_cost.add_argument("--annual-opex", type=float)
    p_cost.add_argument("--power-watts", type=float)
    p_cost.add_argument("--electricity-price", type=float)
    p_cost.add_argument("--pue", type=float, default=1.4)
    p_cost.add_argument("--annual-output-tokens-m", type=float)
    p_cost.add_argument("--annual-requests", type=int)
    p_cost.add_argument("--utilization", type=float, default=0.5)

    p_bench = sub.add_parser("benchmark-plan", help="输出可复现 Benchmark 方案")
    _add_format(p_bench)

    p_gov = sub.add_parser("data-governance", help="数据过期/来源/冲突/版本治理检查")
    _add_format(p_gov)
    p_gov.add_argument("--max-days", type=int, default=30)

    p_mixed = sub.add_parser("mixed-workload", help="混合负载加权估算")
    _add_format(p_mixed)
    p_mixed.add_argument("--concurrency", type=int, required=True)
    p_mixed.add_argument("--entry", action="append", required=True, help="name:share:input:output")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.data_root)
    fmt = getattr(args, "sub_format", None) or args.format

    try:
        if args.command == "validate-data":
            _emit(validate_data_root(root), fmt)
            return 0

        if args.command == "validate-ecosystem":
            _emit(validate_ecosystem_data(root), fmt)
            return 0

        if args.command == "accelerators":
            records = load_records(root / "hardware" / "accelerator-catalog.yaml", "accelerators")
            candidates = select_accelerators(
                records,
                workload=args.workload,
                vendor=args.vendor,
                production_ready=args.production_ready,
            )
            _emit(
                {
                    "count": len(candidates),
                    "accelerators": [
                        {
                            "id": r.get("id"),
                            "vendor": r.get("vendor"),
                            "product_name": r.get("product_name"),
                            "device_type": r.get("device_type"),
                            "primary_workload": r.get("primary_workload"),
                            "production_status": r.get("production_status"),
                            "confidence": r.get("confidence"),
                        }
                        for r in candidates
                    ],
                },
                fmt,
            )
            return 0

        if args.command == "engines":
            records = load_records(root / "engines" / "engine-catalog.yaml", "engines")
            _emit(
                {
                    "engines": [
                        {
                            "engine_id": r.get("engine_id"),
                            "name": r.get("name"),
                            "engine_type": r.get("engine_type"),
                            "lifecycle_status": r.get("lifecycle_status"),
                            "status": r.get("status"),
                        }
                        for r in records
                    ]
                },
                fmt,
            )
            return 0

        if args.command == "compatibility":
            records = load_records(root / "compatibility" / "compatibility-matrix.yaml", "compatibility")
            rows = [r for r in records if str(r.get("accelerator_id")) == args.accelerator]
            _emit({"accelerator_id": args.accelerator, "compatibility": rows}, fmt)
            return 0

        if args.command == "select-engine":
            models, _ = _catalogs(root)
            model = models.get(args.model)
            if not model:
                raise DataError(f"未知模型 {args.model}")
            payload = select_engine(
                model=model,
                accelerator_id=args.accelerator,
                workload_type=args.workload,
                quantization=args.quantization,
                root=root,
            )
            _emit(payload, fmt)
            return 0

        if args.command == "requirements":
            hardware_record = None
            hardware_catalog = None
            if args.accelerator:
                hardware_catalog = load_records(root / "hardware" / "accelerator-catalog.yaml", "accelerators")
                hardware_record = next(
                    (
                        record
                        for record in hardware_catalog
                        if str(record.get("id") or record.get("accelerator_id") or "") == args.accelerator
                    ),
                    None,
                )
            payload = validate_request(
                model_id=args.model,
                accelerator_id=args.accelerator,
                concurrency=args.concurrency,
                online_users=args.users,
                requests_per_minute_per_user=args.rpm,
                input_tokens=args.input,
                output_tokens=args.output,
                precision=args.precision,
                latency_sla=args.latency_sla,
                budget=args.budget,
                servers=args.servers,
                user_memory_gb=args.user_memory_gb,
                hardware_record=hardware_record,
                hardware_catalog=hardware_catalog,
            )
            _emit(payload, fmt)
            return 0

        if args.command == "production-assessment":
            models, hardware = _catalogs(root)
            model = models.get(args.model)
            accelerator = hardware.get(args.hardware)
            if not model:
                raise DataError(f"未知模型 {args.model}")
            if not accelerator:
                raise DataError(f"未知硬件 {args.hardware}")
            payload = build_production_assessment(
                model=model,
                hardware=accelerator,
                concurrent_requests=args.requests,
                input_tokens=args.input,
                output_tokens=args.output,
                precision=args.precision,
                kv_dtype=args.kv_dtype,
                accelerators_per_node=args.per_node,
                framework=args.framework,
            )
            _emit(payload, fmt)
            return 0

        if args.command == "test-prod":
            models, hardware = _catalogs(root)
            model = models.get(args.model)
            accelerator = hardware.get(args.hardware)
            if not model:
                raise DataError(f"未知模型 {args.model}")
            if not accelerator:
                raise DataError(f"未知硬件 {args.hardware}")
            payload = plan_test_and_production(
                model=model,
                hardware=accelerator,
                production_concurrent_requests=args.production_requests,
                test_concurrent_requests=args.test_requests,
                input_tokens=args.input,
                output_tokens=args.output,
                precision=args.precision,
                kv_dtype=args.kv_dtype,
                accelerators_per_node=args.per_node,
            )
            _emit(payload, fmt)
            return 0

        if args.command == "domestic-comparison":
            models, _ = _catalogs(root)
            model = models.get(args.model)
            if not model:
                raise DataError(f"未知模型 {args.model}")
            platforms = [part.strip() for part in args.platforms.split(",") if part.strip()] if args.platforms else None
            payload = domestic_comparison(model=model, root=root, platforms=platforms)
            _emit(payload, fmt)
            return 0

        if args.command == "cost":
            payload = calculate_cost(
                accelerator_count=args.accelerators,
                accelerator_unit_price_usd=args.accelerator_price,
                server_count=args.server_count,
                server_price_usd=args.server_price,
                network_price_usd=args.network_price,
                storage_price_usd=args.storage_price,
                rack_price_usd=args.rack_price,
                cooling_price_usd=args.cooling_price,
                software_license_usd=args.software_license,
                software_maintenance_per_year_usd=args.software_maintenance,
                annual_opex_usd=args.annual_opex,
                accelerator_power_watts=args.power_watts,
                electricity_usd_per_kwh=args.electricity_price,
                pue=args.pue,
                annual_output_tokens_m=args.annual_output_tokens_m,
                annual_requests=args.annual_requests,
                utilization=args.utilization,
            )
            _emit(payload, fmt)
            return 0

        if args.command == "benchmark-plan":
            template = load_yaml(root / "benchmarks" / "benchmark-template.yaml") or {}
            catalog = load_yaml(root / "benchmarks" / "benchmark-catalog.yaml") or {}
            schema_note = catalog.get("schema_note") or {}
            metric_definitions = template.get("metrics") or {}
            payload = {
                "schema_note": schema_note,
                **template,
                "metrics": schema_note.get("metrics") or list(metric_definitions),
                "metric_definitions": metric_definitions,
                "template_source": "references/llm-capacity/benchmarks/benchmark-template.yaml",
                "schema_source": "references/llm-capacity/benchmarks/benchmark-catalog.yaml",
                "records_status": "empty_until_reproducible_measurement",
            }
            _emit(payload, fmt)
            return 0

        if args.command == "data-governance":
            payload = check_data_governance(root, max_days=args.max_days)
            _emit(payload, fmt)
            return 0 if payload.get("ok", True) else 1

        if args.command == "mixed-workload":
            entries = []
            for raw in args.entry:
                parts = raw.split(":")
                if len(parts) != 4:
                    raise DataError("--entry 格式应为 name:share:input:output")
                entries.append(
                    {
                        "name": parts[0],
                        "share": float(parts[1]),
                        "input_tokens": int(parts[2]),
                        "output_tokens": int(parts[3]),
                    }
                )
            _emit(calculate_mixed_workload(entries, concurrency=args.concurrency), fmt)
            return 0

        models, hardware = _catalogs(root)
        if args.command == "models":
            _emit({"models": list(models)}, fmt)
            return 0
        if args.command == "hardware":
            _emit({"hardware": list(hardware)}, fmt)
            return 0

        if args.command == "memory":
            model = models.get(args.model)
            if not model:
                raise DataError(f"未知模型 {args.model}")
            _emit(calculate_weight_memory(model, args.precision).as_dict(), fmt)
            return 0

        if args.command == "kv":
            model = models.get(args.model)
            if not model:
                raise DataError(f"未知模型 {args.model}")
            result = calculate_kv_cache(
                model,
                input_tokens=args.input,
                output_tokens=args.output,
                concurrent_requests=args.requests,
                dtype=args.dtype,
                prefix_tokens=args.prefix,
            )
            _emit(result.as_dict(), fmt)
            return 0

        if args.command == "concurrency":
            result = calculate_concurrency(
                online_users=args.users,
                requests_per_minute_per_user=args.rpm,
                model_share=args.share,
                calls_per_request=args.calls,
                retry_rate=args.retry,
                avg_latency_s=args.latency,
                avg_input_tokens=args.input,
                avg_output_tokens=args.output,
            )
            _emit(result.as_dict(), fmt)
            return 0

        if args.command == "plan":
            model = models.get(args.model)
            accelerator = hardware.get(args.hardware)
            if not model:
                raise DataError(f"未知模型 {args.model}")
            if not accelerator:
                raise DataError(f"未知硬件 {args.hardware}")
            payload = plan_capacity(
                model=model,
                hardware=accelerator,
                precision=args.precision,
                kv_dtype=args.kv_dtype,
                input_tokens=args.input,
                output_tokens=args.output,
                concurrent_requests=args.requests,
                online_users=args.users,
                requests_per_minute_per_user=args.rpm,
                avg_latency_s=args.latency,
                model_share=args.share,
                calls_per_request=args.calls,
                retry_rate=args.retry,
                prefix_tokens=args.prefix,
                runtime_overhead_ratio=args.runtime_overhead,
                safety_fraction=args.safety,
                accelerators_per_node=args.per_node,
                measured_decode_tps_per_accelerator=args.decode_tps_per_accelerator,
                measured_prefill_tps_per_accelerator=args.prefill_tps_per_accelerator,
            )
            _emit(payload, fmt)
            return 0
    except (DataError, ValueError) as exc:
        print(f"llm-capacity-planner: ERROR: {exc}")
        return 2

    return 0
