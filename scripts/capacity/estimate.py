#!/usr/bin/env python3
"""确定性 GPU/模型容量估算器（无网络、无生产操作）。

公式见 references/gpu-capacity-engineering.md；输出符合 schemas/artifacts.schema.json#capacityEstimate。
缺失输入使用显式默认值并标记 ASSUMED，置信度自动降级。
"""
import argparse
import json
import math
import sys

GIB = 1024 ** 3


def parse():
    p = argparse.ArgumentParser()
    p.add_argument("--params-b", type=float, help="model parameters in billions")
    p.add_argument("--bits", type=float, default=16, choices=[16, 8, 4])
    p.add_argument("--layers", type=int)
    p.add_argument("--kv-heads", type=int)
    p.add_argument("--head-dim", type=int)
    p.add_argument("--context", type=int, default=4096)
    p.add_argument("--concurrency", type=int, default=1)
    p.add_argument("--gpu-memory-gib", type=float, default=48)
    p.add_argument("--gpus", type=int, default=1)
    p.add_argument("--safety", type=float, default=0.15)
    p.add_argument("--kv-bytes", type=float, default=2)
    p.add_argument("--framework-overhead-gib", type=float, default=1.5)
    p.add_argument("--other-models-gib", type=float, default=0.0)
    p.add_argument("--replicas", type=int, default=1)
    p.add_argument("--prompt-tokens", type=int)
    p.add_argument("--output-tokens", type=int)
    p.add_argument("--prefill-tps", type=float)
    p.add_argument("--decode-tps", type=float)
    p.add_argument("--out", help="write JSON result to path")
    p.add_argument("--explain", action="store_true", help="print formula text")
    return p.parse_args()


def main():
    a = parse()
    assumptions = []
    core_given = a.params_b is not None
    detail_given = a.layers is not None and a.kv_heads is not None and a.head_dim is not None
    if a.params_b is None:
        print("FAIL: --params-b is required (no model provided)", file=sys.stderr)
        return 1
    if a.layers is None:
        a.layers = 32; assumptions.append("layers=32 assumed")
    if a.kv_heads is None:
        a.kv_heads = 8; assumptions.append("kv_heads=8 assumed (GQA not verified)")
    if a.head_dim is None:
        a.head_dim = 128; assumptions.append("head_dim=128 assumed")
    if a.prefill_tps is None:
        assumptions.append("prefill_tps not provided; TTFT not computed")
    if a.decode_tps is None:
        assumptions.append("decode_tps not provided; TPOT not computed")
    assumptions.append("quantization overhead factor=0.08 (ASSUMED)")
    assumptions.append("safety margin={0} (ASSUMED)".format(a.safety))

    weights_gib = (a.params_b * 1e9 * a.bits / 8 * 1.08) / GIB
    kv_per_token_bytes = 2 * a.layers * a.kv_heads * a.head_dim * a.kv_bytes
    kv_req_gib = kv_per_token_bytes * a.context / GIB
    total = a.gpu_memory_gib * a.gpus
    free = total * (1 - a.safety) - weights_gib * a.replicas \
        - a.framework_overhead_gib * a.replicas - a.other_models_gib
    n_max = max(0, int(math.floor(free / kv_req_gib))) if kv_req_gib > 0 else 0
    latency = {}
    if a.prefill_tps and a.prompt_tokens:
        latency["ttft_seconds"] = round(a.prompt_tokens / a.prefill_tps, 3)
    else:
        latency["ttft_seconds"] = "PENDING"
    if a.decode_tps:
        latency["tpot_seconds"] = round(1 / a.decode_tps, 4)
        latency["throughput_tps"] = round(n_max * a.decode_tps, 2)
        if a.output_tokens:
            latency["e2e_seconds"] = round(
                (latency["ttft_seconds"] if isinstance(latency["ttft_seconds"], float) else 0)
                + a.output_tokens * latency["tpot_seconds"], 3)
    else:
        latency["tpot_seconds"] = "PENDING"
        latency["throughput_tps"] = "PENDING"
    if detail_given and core_given and a.prefill_tps and a.decode_tps:
        confidence = "high"
    elif core_given and detail_given:
        confidence = "medium"
    else:
        confidence = "low"
    recommendation = {
        "minimum": "1 replica, context {0}, concurrency 1 if N_max >= 1 (W={1:.1f} GiB)".format(a.context, weights_gib),
        "recommended": "target concurrency {0} requires N_max >= {0}; current N_max={1}".format(a.concurrency, n_max),
        "production": "add redundancy, measured SLO and headroom; do NOT treat estimate as SLA",
    }
    result = {
        "schema_version": "2.0",
        "inputs": {
            "params_b": a.params_b, "bits": a.bits, "layers": a.layers,
            "kv_heads": a.kv_heads, "head_dim": a.head_dim, "context": a.context,
            "concurrency": a.concurrency, "gpu_memory_gib": a.gpu_memory_gib,
            "gpus": a.gpus, "replicas": a.replicas, "safety": a.safety,
        },
        "weights_gib": round(weights_gib, 2),
        "kv_per_request_gib": round(kv_req_gib, 4),
        "kv_total_gib": round(kv_req_gib * a.concurrency, 2),
        "headroom_gib": round(free, 2),
        "max_concurrent_contexts": n_max,
        "latency": latency,
        "recommendation": recommendation,
        "assumptions": assumptions,
        "confidence": confidence,
        "status": "ASSUMED" if assumptions else "VERIFIED",
        "note": "Estimates only. No new inference load may be started on the observed host (R7).",
    }
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if a.explain:
        print("W=params*1e9*bits/8*(1+q_overhead)/GiB; KV_req=2*layers*kv_heads*head_dim*kv_bytes*context/GiB; "
              "Free=mem*gpus*(1-safety)-W*replicas-overhead-other; N_max=floor(Free/KV_req)")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print("capacity estimate written:", a.out)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
