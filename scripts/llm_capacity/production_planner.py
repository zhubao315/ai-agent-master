"""Round 03 企业级生产验收与决策能力。

不伪造实测性能、价格、兼容性或交付状态；缺失数据以 None + warnings 表达。
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from .data import index_by, load_records
from .engine_selector import ALLOWED_COMPAT, select_engine
from .planner import plan_capacity

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_ROOT = REPO_ROOT / "references" / "llm-capacity"


def _ceil_div(a: int | float, b: int | float) -> int:
    return int(math.ceil(a / b))


def _known(values: list[float | int | None]) -> list[float]:
    return [float(v) for v in values if isinstance(v, (int, float))]


def _sum_known(values: list[float | int | None]) -> float | None:
    known = _known(values)
    return round(sum(known), 2) if known else None


def _round(value: float | None, digits: int = 3) -> float | None:
    return None if value is None else round(value, digits)


def render_mermaid_topology(node_count: int, accelerators_per_node: int = 8, title: str = "8-GPU inference node") -> str:
    nodes = max(1, node_count)
    per_node = max(1, accelerators_per_node)
    lines = [
        "graph TD",
        f"  LB[Load Balancer + Unified API Gateway]",
    ]
    for node in range(1, nodes + 1):
        lines.append(f"  N{node}[{title} {node}]")
        lines.append(f"  LB --> N{node}")
        for gpu in range(1, per_node + 1):
            lines.append(f"  N{node} --> N{node}G{gpu}[GPU/NPU {gpu}]")
        if per_node >= 2:
            lines.append(f"  N{node} --> FABRIC{node}[NVLink/HCCS/InfiniBand/RoCE intranode fabric]")
        if node == 1 and nodes > 1:
            lines.append("  LB --> SW")
    if nodes > 1:
        lines.append("  SW[Spine/Leaf switch + multi-node interconnect]")
        for node in range(1, nodes + 1):
            lines.append(f"  SW --> N{node}")
    return "\n".join(lines)


def build_production_assessment(
    *,
    model: dict[str, Any],
    hardware: dict[str, Any],
    concurrent_requests: int = 50,
    input_tokens: int = 4096,
    output_tokens: int = 1024,
    precision: str = "BF16",
    kv_dtype: str = "FP8",
    accelerators_per_node: int = 8,
    runtime_overhead_ratio: float = 0.10,
    framework: str = "vLLM",
) -> dict[str, Any]:
    """场景 A：企业级单模型生产部署，输出 conservative / baseline / aggressive 三档。"""
    hardware = {**hardware, "accelerator_id": hardware.get("accelerator_id") or hardware.get("id") or "unknown"}

    def tier(name: str, *, safety: float, kv: str, concurrency: int, node_n_plus_1: bool) -> dict[str, Any]:
        result = plan_capacity(
            model=model,
            hardware=hardware,
            precision=precision,
            kv_dtype=kv,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            concurrent_requests=concurrency,
            runtime_overhead_ratio=runtime_overhead_ratio,
            safety_fraction=safety,
        )
        accelerators = int(result["memory"]["memory_bound_accelerators"])
        nodes = _ceil_div(accelerators, accelerators_per_node)
        nodes_n_plus_1 = nodes * 2
        gpu_level_n_plus_1 = accelerators + 1
        gpu_level_nodes = _ceil_div(gpu_level_n_plus_1, accelerators_per_node)
        model_weights_gb = result["weights"]["total_gb"]
        result["bom"]["servers"] = {"count": nodes, "accelerators_per_node": accelerators_per_node}
        result["warnings"] = [
            warning for warning in result["warnings"] if warning != "缺少 accelerators_per_node，无法计算服务器节点数"
        ]
        return {
            "tier": name,
            "precision": precision,
            "kv_dtype": kv,
            "safety_fraction": safety,
            "concurrent_requests": concurrency,
            "accelerator_count": accelerators,
            "node_count": nodes,
            "node_count_gpu_level_nplus1": gpu_level_nodes,
            "node_count_node_level_nplus1": nodes_n_plus_1,
            "accelerators_per_node": accelerators_per_node,
            "single_card": {
                "memory_capacity_gb": hardware.get("memory_capacity_gb"),
                "usable_memory_gb": result["memory"]["usable_per_accelerator_gb"],
                "model_weight_gb": round(model_weights_gb, 3),
                "target_concurrent_fit": accelerators == 1,
                "note": "single_card target_concurrent_fit 已含当前并发 KV/runtime；模型加载-only fit 不等于 SLA",
            },
            "single_machine": {
                "total_memory_gb": (
                    None
                    if hardware.get("memory_capacity_gb") is None
                    else float(hardware["memory_capacity_gb"]) * accelerators_per_node
                ),
                "required_accelerators": accelerators,
                "can_fit_in_one_8card_node": accelerators <= accelerators_per_node,
            },
            "tensor_parallel": min(accelerators, accelerators_per_node),
            "pipeline_parallel": max(1, _ceil_div(accelerators, accelerators_per_node)),
            "data_parallel": 1,
            "expert_parallel": "conditional" if model.get("architecture") == "moe" else "not_required",
            "network": {
                "intra_node": hardware.get("interconnect") or hardware.get("interconnect_type") or "按 8 卡整机拓扑核实",
                "multi_node": nodes > 1,
                "interconnect_bandwidth_gbps": hardware.get("interconnect_bandwidth_gbps"),
                "external": "统一 API 网关；节点间模型并行需要高速互联；外部 Token 流带宽按实测估算",
            },
            "storage": {
                "model_weights_per_replica_gb": round(model_weights_gb, 3),
                "model_store_gb": round(model_weights_gb * max(1, nodes), 3),
                "cache_disk_gb": None,
                "logs_gb": None,
                "model_versions": "灰度发布需要旧/新版本空间；不能按单版本计算",
            },
            "memory": result["memory"],
            "kv_cache": result["kv_cache"],
            "bom": {
                "accelerators": accelerators + (1 if name == "conservative" else 0),
                "servers": nodes,
                "cpu": None,
                "memory_gb": None,
                "nvme_gb": round(model_weights_gb * max(1, nodes), 3),
                "network": "10/25GbE + 节点间高速互联；端口与交换机数量待拓扑验证",
                "rack": None,
                "power": None,
                "note": "未提供价格与机房约束；BOM 只输出数量线索，不输出采购总价",
            },
            "topology_mermaid": render_mermaid_topology(nodes, accelerators_per_node),
            "high_availability": [
                "统一网关鉴权、按校/租户配额、审计与限流",
                "OpenAI-compatible API + monitoring + logs + tracing",
                "TTFT/TPOT/P95/P99/KV/Preemption/ErrorRate 监控",
                "模型版本管理、灰度发布、回滚、故障恢复",
                "GPU 级 N+1 / 节点级 N+1 取决于可接受故障域",
            ],
            "sla_risks": result["warnings"],
        }

    baseline = tier("baseline", safety=0.15, kv=kv_dtype, concurrency=concurrent_requests, node_n_plus_1=False)
    conservative = tier(
        "conservative",
        safety=0.20,
        kv="BF16",
        concurrency=_ceil_div(concurrent_requests * 1.2, 1),
        node_n_plus_1=True,
    )
    aggressive = tier("aggressive", safety=0.10, kv=kv_dtype, concurrency=concurrent_requests, node_n_plus_1=False)

    return {
        "module": "llm-capacity-planner",
        "mode": "production_acceptance_scenario_a",
        "scenario": "50 concurrent, 70B Dense BF16, FP8/INT8 allowed, vLLM, OpenAI-compatible, HA/monitoring/logs/recovery",
        "procurement": {
            "server_form": "标准 8 卡整机；不拆成 3 卡/2 卡小节点",
            "accelerator_count": baseline["accelerator_count"],
            "server_count": baseline["node_count"],
            "gpu_level_nplus1_accelerators": baseline["accelerator_count"] + 1,
            "node_level_nplus1_nodes": baseline["node_count_node_level_nplus1"],
            "recommendation": "先按 baseline 单台/单池 PoC，再按 SLA 与真实 Benchmark 决定 GPU 级 N+1 或节点级 N+1",
            "capex": None,
            "pricing_note": "无实际询价，不输出预算；使用 cost 命令传入价格",
        },
        "model_id": model.get("model_id"),
        "hardware_id": hardware.get("accelerator_id"),
        "framework": framework,
        "assumptions": {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "concurrent_requests": concurrent_requests,
            "requires_explicit_arrival_rate": "并发数不足以唯一确定硬件；需要请求到达率、延迟目标、长度分布和利用率校准",
            "no_real_benchmark": "性能字段为空；不承诺 SLA",
            "topology": "标准 8 卡整机；TP/PP/DP/EP 需框架与硬件验证",
        },
        "tiers": {
            "conservative": conservative,
            "baseline": baseline,
            "aggressive": aggressive,
        },
        "fp8_or_int8_alternative": tier(
            "fp8_int8_alternative", safety=0.15, kv="FP8", concurrency=concurrent_requests, node_n_plus_1=False
        ),
    }


def plan_enterprise_multi_model(
    entries: list[dict[str, Any]],
    *,
    hardware: dict[str, Any],
    accelerators_per_node: int = 8,
    safety_fraction: float = 0.20,
) -> dict[str, Any]:
    """场景 B：多模型共享集群的保守初估 + 资源治理建议。"""
    memory_capacity = float(hardware.get("memory_capacity_gb") or 0)
    usable_per_accelerator = memory_capacity * (1.0 - safety_fraction)
    rows: list[dict[str, Any]] = []
    total_accelerators = 0
    total_memory_gb = 0.0
    known_counts = 0

    for index, entry in enumerate(entries):
        model = entry.get("model") or {}
        model_type = str(model.get("model_type", "chat")).lower()
        model_id = model.get("model_id") or entry.get("model_id") or f"model-{index}"
        row: dict[str, Any] = {"model_id": model_id, "model_type": model_type, "kind": "generative_llm"}
        if model_type in {"embedding", "reranker"}:
            memory_gb = entry.get("memory_gb")
            accelerators = entry.get("accelerators")
            if accelerators is None and isinstance(memory_gb, (int, float)) and usable_per_accelerator > 0:
                accelerators = max(1, _ceil_div(float(memory_gb), usable_per_accelerator))
            row.update(
                {
                    "kind": model_type,
                    "memory_gb": memory_gb,
                    "accelerators": accelerators,
                    "status": "known" if accelerators is not None else "unknown",
                    "note": f"{model_type} 不走 Decoder KV 公式；需按实际服务/批量窗口实测",
                }
            )
            if isinstance(accelerators, int):
                total_accelerators += accelerators
                known_counts += accelerators
            if isinstance(memory_gb, (int, float)):
                total_memory_gb += float(memory_gb)
            rows.append(row)
            continue

        result = plan_capacity(
            model=model,
            hardware=hardware,
            precision=entry.get("precision", "BF16"),
            kv_dtype=entry.get("kv_dtype", "FP8"),
            input_tokens=int(entry.get("input_tokens", 4096)),
            output_tokens=int(entry.get("output_tokens", 1024)),
            concurrent_requests=int(entry.get("concurrent_requests", 1)),
            safety_fraction=safety_fraction,
        )
        accelerators = int(result["memory"]["memory_bound_accelerators"])
        total_accelerators += accelerators
        known_counts += accelerators
        total_memory_gb += float(result["memory"]["total_required_gb"])
        row.update(
            {
                "accelerators": accelerators,
                "memory_gb": result["memory"]["total_required_gb"],
                "memory_bound_accelerators": accelerators,
                "kv_cache_gb": result["kv_cache"]["total_gb"],
                "weights_gb": result["weights"]["total_gb"],
            }
        )
        rows.append(row)

    return {
        "mode": "multi_model_shared_cluster",
        "models": rows,
        "accelerators_known_sum": total_accelerators,
        "accelerators_known_sum_per_model": known_counts,
        "memory_known_sum_gb": round(total_memory_gb, 3),
        "nodes_known_lower_bound": _ceil_div(total_accelerators, accelerators_per_node) if total_accelerators else None,
        "resource_isolation": [
            "按模型/租户/校设置 GPU 池或优先级；独占卡与共卡分开规划",
            "Embedding/Reranker 常驻小模型与 70B LLM 分池",
            "主模型 70B、推理模型 32B、业务模型 14B、轻量模型 7B 分级路由",
            "显存预留、KV Cache 隔离、CPU/内存配额、IO 隔离",
        ],
        "scheduling": [
            "priority classes + max concurrency + per-tenant quotas",
            "按模型预热；避免频繁 load/unload；空闲模型 unload 与冷启动成本权衡",
            "Prefix Cache 仅共享可安全复用的系统提示词/教材前缀；跨租户敏感上下文不得共享",
            "dynamic scaling 受显存碎片、碎片整理、争抢和 KV block 空闲率影响",
        ],
        "memory_fragmentation": ["memory fragmentation / 显存碎片：按显存池分池", "定期观察 KV Cache usage + Preemption", "为大模型预留连续显存/权重加载空间"],
        "resource_contention": ["Prefill/Decode 争抢", "Embedding 批量任务与 LLM 生成争抢", "图片/视频任务与 LLM 分池"],
        "elastic_scaling": ["按 P95/P99 + KV + Queue + Preemption 扩容", "先提高 per-instance concurrency 再加实例，受显存约束", "多模型混合需整机/整卡粒度评估"],
        "warnings": [
            "结果为各模型保守显存下界汇总，不等于共卡可行性",
            "未实现真实 scheduler、GPU fragmentation 或 perf 仿真",
            "Embedding/Reranker/视频模型缺显存数据时保持 unknown",
            "Agent 服务通常调用主 LLM + Embedding + Reranker + 工具，需要按调用链拆分",
        ],
    }


def plan_test_and_production(
    *,
    model: dict[str, Any],
    hardware: dict[str, Any],
    production_concurrent_requests: int = 50,
    test_concurrent_requests: int | None = None,
    input_tokens: int = 4096,
    output_tokens: int = 1024,
    precision: str = "BF16",
    kv_dtype: str = "FP8",
    accelerators_per_node: int = 8,
) -> dict[str, Any]:
    """场景 D：测试环境与生产环境分离。"""
    test_requests = test_concurrent_requests or max(5, _ceil_div(production_concurrent_requests * 20, 100))

    def calc(requests: int, safety: float, runtime: float) -> dict[str, Any]:
        result = plan_capacity(
            model=model,
            hardware=hardware,
            precision=precision,
            kv_dtype=kv_dtype,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            concurrent_requests=requests,
            safety_fraction=safety,
            runtime_overhead_ratio=runtime,
        )
        accelerators = int(result["memory"]["memory_bound_accelerators"])
        return {
            "accelerators": accelerators,
            "nodes": _ceil_div(accelerators, accelerators_per_node),
            "memory_gb": result["memory"]["total_required_gb"],
            "result": result,
        }

    test_base = calc(test_requests, 0.10, 0.10)
    test_peak = calc(max(test_requests, production_concurrent_requests), 0.10, 0.10)
    prod_base = calc(production_concurrent_requests, 0.20, 0.10)
    prod_peak = calc(_ceil_div(production_concurrent_requests * 120, 100), 0.20, 0.10)

    model_weights_gb = test_base["result"]["weights"]["total_gb"]
    return {
        "test_environment": {
            "purposes": ["开发调试", "模型验证", "功能测试", "性能压测", "故障演练"],
            "baseline": test_base,
            "peak": test_peak,
            "cpu": None,
            "memory_gb": None,
            "nvme_gb": round(model_weights_gb, 3),
            "network": "测试可用 10GbE；压测需验证不影响生产链路",
            "logs_and_monitoring": "TTFT/TPOT/P95/P99/KV/Preemption/ErrorRate",
            "isolation": "网络、账号、数据、模型版本与 GPU 与生产分离",
        },
        "production": {
            "purposes": ["正式推理", "高可用", "扩容", "故障恢复", "版本管理", "灰度发布"],
            "baseline": prod_base,
            "peak": prod_peak,
            "cpu": None,
            "memory_gb": None,
            "nvme_gb": round(model_weights_gb * max(1, prod_base["nodes"]), 3),
            "network": "10/25GbE + HA load balancer + multi-node interconnect",
            "redundancy": "GPU 级 N+1 / 节点级 N+1 / 地域容灾取决于 SLA",
            "storage": ["模型文件", "缓存盘", "日志空间", "备份", "模型多版本"],
            "model_versioning": "灰度 + rollback + checksum",
        },
        "combined_if_separate": {
            "accelerators": test_base["accelerators"] + prod_base["accelerators"],
            "nodes": test_base["nodes"] + prod_base["nodes"],
            "note": "测试与生产分离时资源不得互算可用容量；若同机复用需单独验证",
        },
        "resource_reuse": ["测试空闲资源不能计入生产可用容量", "共享集群需 namespace + quota + priority + isolation"],
        "not_double_counted": True,
    }


def domestic_comparison(
    *,
    model: dict[str, Any],
    root: Path | str = DEFAULT_DATA_ROOT,
    platforms: list[str] | None = None,
) -> dict[str, Any]:
    """场景 C：NVIDIA vs 国产算力替代对比，只基于已登记证据。"""
    root = Path(root)
    accelerators = load_records(root / "hardware/accelerator-catalog.yaml", "accelerators")
    accel_by_id = index_by(accelerators, "id") | index_by(accelerators, "accelerator_id")
    compat = load_records(root / "compatibility/compatibility-matrix.yaml", "compatibility")
    engines = index_by(load_records(root / "engines/engine-catalog.yaml", "engines"), "engine_id")

    platform_specs = platforms or [
        "h200-sxm",
        "ascend-910c",
        "kunlunxin-p800",
        "cambricon-mlu370",
        "hygon-k200",
        "metax-c500",
        "moore-s5000",
    ]

    rows = []
    for accel_id in platform_specs:
        record = accel_by_id.get(accel_id)
        vendor = record.get("vendor") if record else "unknown"
        rows_compat = [row for row in compat if row.get("accelerator_id") == accel_id]
        best_status = "unknown"
        for status in ALLOWED_COMPAT | {"experimental", "planned", "unsupported"}:
            if any(row.get("status") == status for row in rows_compat):
                best_status = status
                break
        if any(row.get("status") in ALLOWED_COMPAT for row in rows_compat):
            best_status = "official_or_vendor_or_community"

        engine_id = None
        if accel_id == "h200-sxm":
            engine_id = "vllm"
        elif accel_id == "ascend-910c":
            engine_id = "mindie"
        elif accel_id == "kunlunxin-p800":
            engine_id = "kunlunxin-native"
        elif accel_id == "cambricon-mlu370":
            engine_id = "magicmind"
        elif accel_id == "hygon-k200":
            engine_id = "hygon-runtime"
        elif accel_id == "metax-c500":
            engine_id = "mxmaca"
        elif accel_id == "moore-s5000":
            engine_id = "musa"

        selection = select_engine(
            model=model,
            accelerator_id=accel_id,
            workload_type="ascend_production" if accel_id.startswith("ascend") else "general_api",
            quantization="BF16",
            root=root,
        )
        recommended = selection.get("recommended") or {}

        confidence = record.get("confidence", "D") if record else "D"
        production_status = record.get("production_status", "unknown") if record else "unknown"
        compatible = bool(selection.get("recommended"))
        production_ready_candidate = bool(
            compatible
            and production_status == "shipping"
            and confidence in {"A", "B"}
            and recommended.get("compatibility_status") in ALLOWED_COMPAT
        )
        real_machine_verified = bool(record.get("real_machine_verified", False)) if record else False
        production_ready = production_ready_candidate and real_machine_verified

        rows.append(
            {
                "platform": accel_id,
                "vendor": vendor,
                "product_name": record.get("product_name") if record else None,
                "product_form": record.get("product_form") if record else None,
                "memory_capacity_gb": record.get("memory_capacity_gb") if record else None,
                "production_status": production_status,
                "confidence": confidence,
                "recommended_engine": recommended.get("engine_id") or engine_id,
                "preferred_engine_catalog_record": bool(engine_id and engine_id in engines),
                "compatibility_status": recommended.get("compatibility_status") or best_status,
                "compatibility_evidence_url": recommended.get("evidence_url"),
                "model_adaptation": "unknown" if not compatible else "按已登记兼容状态，仍需模型级实测",
                "software_maturity": confidence if confidence in {"A", "B"} else "D",
                "deployment_complexity": "high" if accel_id != "h200-sxm" else "medium",
                "ops_requirements": ["厂商 runtime", "driver/CANN/ROCm/MUSA/MXMACA", "kernel/operator", "monitoring", "version pinning"],
                "extensibility": "unknown" if confidence == "D" else "按厂商生态",
                "migration_cost": "high" if accel_id != "h200-sxm" else "low_to_medium",
                "risks": selection.get("warnings", []) + [
                    "无实测 Benchmark 时不能比较性能",
                    "无采购价时不能比较总体成本",
                    "未核实硬件不能作为生产就绪",
                ],
                "production_ready_candidate": production_ready_candidate,
                "production_ready": production_ready,
                "real_machine_verified": real_machine_verified,
                "requires_real_machine_validation": not real_machine_verified,
            }
        )

    return {
        "mode": "domestic_heterogeneous_replacement",
        "model_id": model.get("model_id"),
        "comparison_rules": [
            "同一模型版本、同一量化、同一输入输出、同一并发、同一 SLA、同一测试口径",
            "理论估算 / 厂商数据 / 实测数据分开",
            "兼容性硬门槛优先于性能或成本评分",
        ],
        "platforms": rows,
        "recommendation": "先选 1 个已有兼容证据平台做 PoC；D 级国产平台只列候选，不承诺生产就绪",
    }


def calculate_cost(
    *,
    accelerator_count: int,
    accelerator_unit_price_usd: float | None = None,
    server_count: int | None = None,
    server_price_usd: float | None = None,
    network_price_usd: float | None = None,
    storage_price_usd: float | None = None,
    rack_price_usd: float | None = None,
    cooling_price_usd: float | None = None,
    software_license_usd: float | None = None,
    software_maintenance_per_year_usd: float | None = None,
    annual_opex_usd: float | None = None,
    accelerator_power_watts: float | None = None,
    electricity_usd_per_kwh: float | None = None,
    pue: float = 1.4,
    annual_output_tokens_m: float | None = None,
    annual_requests: int | None = None,
    utilization: float = 0.5,
    hours_per_year: int = 8760,
    cost_multiplier_low: float = 0.8,
    cost_multiplier_high: float = 1.2,
) -> dict[str, Any]:
    """参数化 CAPEX / OPEX / TCO；没有输入价格就输出 null，不编造报价。"""
    if accelerator_count <= 0:
        raise ValueError("accelerator_count 必须为正")
    if not 0 < utilization <= 1:
        raise ValueError("utilization 必须在 (0, 1]")

    inferred_servers = server_count
    capex_components = {
        "accelerators": accelerator_count * accelerator_unit_price_usd if accelerator_unit_price_usd is not None else None,
        "servers": (inferred_servers or 0) * server_price_usd if server_price_usd is not None else None,
        "network": network_price_usd,
        "storage": storage_price_usd,
        "rack": rack_price_usd,
        "cooling": cooling_price_usd,
        "software_license": software_license_usd,
    }
    capex_known_sum = _sum_known(list(capex_components.values()))
    capex = capex_known_sum
    capex_complete = accelerator_unit_price_usd is not None and (
        inferred_servers in (None, 0) or server_price_usd is not None
    )

    annual_power_cost = None
    if accelerator_power_watts is not None and electricity_usd_per_kwh is not None:
        annual_kwh = accelerator_count * accelerator_power_watts / 1000.0 * hours_per_year * pue
        annual_power_cost = round(annual_kwh * electricity_usd_per_kwh, 2)

    annual_software_cost = None
    if software_maintenance_per_year_usd is not None:
        annual_software_cost = software_maintenance_per_year_usd
    annual_opex_components = [annual_opex_usd, annual_power_cost, annual_software_cost]
    annual_opex = _sum_known(annual_opex_components)
    annual_opex_complete = any(v is not None for v in annual_opex_components)

    tco_3y = None
    if capex is not None or annual_opex is not None:
        tco_3y = round((capex or 0.0) + (annual_opex or 0.0) * 3.0, 2)

    total_3y_output_tokens_m = None
    if annual_output_tokens_m is not None:
        total_3y_output_tokens_m = annual_output_tokens_m * 3.0
    cost_per_million_output_tokens = None
    if tco_3y is not None and total_3y_output_tokens_m:
        cost_per_million_output_tokens = round(tco_3y / (total_3y_output_tokens_m * utilization), 4)
    cost_per_request = None
    if tco_3y is not None and annual_requests:
        cost_per_request = round(tco_3y / (annual_requests * 3.0 * utilization), 4)

    idle_waste_3y = None
    if tco_3y is not None:
        idle_waste_3y = round(tco_3y * (1.0 - utilization), 2)

    sensitivity = None
    if tco_3y is not None:
        sensitivity = {
            "low_10pct": round(tco_3y * 0.9, 2),
            "base": tco_3y,
            "high_10pct": round(tco_3y * 1.1, 2),
            "scenario_range_low": round(tco_3y * cost_multiplier_low, 2),
            "scenario_range_high": round(tco_3y * cost_multiplier_high, 2),
            "note": "敏感性/区间是假设扰动，不是市场报价",
        }
    cost_range_3y = None if sensitivity is None else {"low": sensitivity["scenario_range_low"], "high": sensitivity["scenario_range_high"]}

    return {
        "currency": "USD",
        "capex": _round(capex, 2),
        "capex_known_sum": _round(capex_known_sum, 2),
        "capex_complete": capex_complete,
        "capex_components": {k: _round(v, 2) for k, v in capex_components.items()},
        "annual_opex": _round(annual_opex, 2),
        "annual_opex_complete": annual_opex_complete,
        "annual_opex_components": {k: _round(v, 2) for k, v in zip(["annual_opex", "annual_power_cost", "software_maintenance"], annual_opex_components)},
        "annual_power_cost": annual_power_cost,
        "tco_3y": _round(tco_3y, 2),
        "cost_per_million_output_tokens": cost_per_million_output_tokens,
        "cost_per_request": cost_per_request,
        "resource_utilization": utilization,
        "idle_waste_3y": idle_waste_3y,
        "cost_range_3y": cost_range_3y,
        "sensitivity": sensitivity,
        "price_variables": [
            "accelerator_unit_price_usd",
            "server_count + server_price_usd（如果加速卡不含在服务器报价内）",
            "network_price_usd / ports / switches",
            "storage_price_usd / NVMe / SAN",
            "rack_price_usd",
            "cooling_price_usd / PUE",
            "software_license_usd + software_maintenance_per_year_usd",
            "annual_opex_usd（运维人力/维保）",
            "accelerator_power_watts + electricity_usd_per_kwh",
            "annual_output_tokens_m / annual_requests / utilization",
        ],
        "status": "complete_known_components" if (capex_complete or annual_opex_complete) else "no_price_data",
        "note": "价格缺失不能编造；本函数只对调用方传入的数字求和。",
    }
