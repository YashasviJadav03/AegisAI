"""Inference concurrency, latency, throughput, and cost benchmarking."""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from aegis.data.schemas import DatasetRecord
from aegis.evaluation.metrics import evaluate_predictions
from aegis.models.base import ModelAdapter, ModelRequest, ModelResponse


def benchmark_adapter_concurrency(
    name: str,
    adapter: ModelAdapter,
    records: list[DatasetRecord],
    concurrencies: list[int] | None = None,
    cost_per_1k_input: float = 0.0001,
    cost_per_1k_output: float = 0.0002,
    gpu_hourly_rate_usd: float = 0.0,
) -> dict[str, Any]:
    """Warm up and benchmark an adapter across concurrency levels."""
    levels = concurrencies or [1, 4, 8, 16]
    if not records:
        raise ValueError("Benchmark requires at least 1 record")

    # Warmup single request
    adapter.generate(ModelRequest(text=records[0].raw_text, seed=records[0].seed))

    level_results: list[dict[str, Any]] = []
    for conc in levels:
        t0 = time.perf_counter()

        def _run_one(rec: DatasetRecord) -> ModelResponse:
            return adapter.generate(ModelRequest(text=rec.raw_text, seed=rec.seed))

        with ThreadPoolExecutor(max_workers=conc) as pool:
            responses = list(pool.map(_run_one, records))
        elapsed_s = max(1e-6, time.perf_counter() - t0)

        latencies = np.array([r.latency_ms for r in responses], dtype=float)
        total_out_tokens = sum(r.usage.output_tokens for r in responses)
        total_in_tokens = sum(r.usage.input_tokens for r in responses)
        eval_summary = evaluate_predictions(records, responses)["overall"]

        api_cost = (
            (total_in_tokens / 1000.0) * cost_per_1k_input
            + (total_out_tokens / 1000.0) * cost_per_1k_output
        )
        gpu_cost = gpu_hourly_rate_usd * (elapsed_s / 3600.0)
        total_cost = api_cost + gpu_cost

        level_results.append(
            {
                "concurrency": conc,
                "num_requests": len(records),
                "elapsed_s": round(elapsed_s, 4),
                "requests_per_sec": round(len(records) / elapsed_s, 2),
                "tokens_per_sec": round(total_out_tokens / elapsed_s, 2),
                "latency_p50_ms": round(float(np.percentile(latencies, 50)), 3),
                "latency_p95_ms": round(float(np.percentile(latencies, 95)), 3),
                "mean_tpot_ms": round(
                    float(np.mean(latencies)) / max(1.0, total_out_tokens / len(records)), 4
                ),
                "schema_validity": eval_summary["schema_validity"],
                "record_exact_match": eval_summary["record_exact_match"],
                "cost_per_request_usd": round(total_cost / len(records), 6),
                "is_mock": any(r.is_mock for r in responses),
            }
        )

    return {
        "variant": name,
        "model_id": adapter.model_id,
        "model_revision": adapter.model_revision,
        "levels": level_results,
    }


def save_benchmark_report(report: dict[str, Any], json_path: Path, md_path: Path) -> None:
    """Save benchmark results to JSON and Markdown."""
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    lines = [
        "# AegisAI Inference Benchmark Report",
        "",
        f"- **Records per concurrency level**: {report.get('num_records', 0)}",
        "",
        "| Variant | Concurrency | Req/s | Tokens/s | p50 (ms) | p95 (ms) | Schema Validity | Record EM | Mock? |",  # noqa: E501
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for v in report.get("variants", []):
        for lvl in v.get("levels", []):
            lines.append(
                f"| `{v['variant']}` | {lvl['concurrency']} | {lvl['requests_per_sec']} | "
                f"{lvl['tokens_per_sec']} | {lvl['latency_p50_ms']} | {lvl['latency_p95_ms']} | "
                f"{lvl['schema_validity']} | {lvl['record_exact_match']} | {lvl['is_mock']} |"
            )
    md_path.write_text("\n".join(lines), encoding="utf-8")
