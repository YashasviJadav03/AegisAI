"""CSV and Markdown evaluation report writers."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


def write_evaluation_csv(report: dict[str, Any], output_csv: Path) -> None:
    """Write model-level and slice-level summary metrics to a CSV file."""
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "model_key",
        "model_id",
        "is_mock",
        "slice_type",
        "slice_name",
        "count",
        "schema_validity",
        "record_exact_match",
        "macro_field_exact_match",
        "line_item_f1",
        "numeric_consistency_rate",
        "missing_field_hallucination_rate",
        "abstention_precision",
        "abstention_recall",
        "latency_p50_ms",
        "latency_p95_ms",
    ]
    rows: list[dict[str, Any]] = []
    def _row(
        m_key: str,
        m_id: str,
        mock_flag: bool,
        slice_type: str,
        slice_name: str,
        agg: dict[str, Any],
    ) -> dict[str, Any]:
        lat = agg.get("latency_ms", {})
        return {
            "model_key": m_key,
            "model_id": m_id,
            "is_mock": mock_flag,
            "slice_type": slice_type,
            "slice_name": slice_name,
            "count": agg.get("count", 0),
            "schema_validity": agg.get("schema_validity", 0.0),
            "record_exact_match": agg.get("record_exact_match", 0.0),
            "macro_field_exact_match": agg.get("macro_field_exact_match", 0.0),
            "line_item_f1": agg.get("line_item_f1", 0.0),
            "numeric_consistency_rate": agg.get("numeric_consistency_rate", 0.0),
            "missing_field_hallucination_rate": agg.get("missing_field_hallucination_rate", 0.0),
            "abstention_precision": agg.get("abstention_precision", 0.0),
            "abstention_recall": agg.get("abstention_recall", 0.0),
            "latency_p50_ms": lat.get("p50", 0.0),
            "latency_p95_ms": lat.get("p95", 0.0),
        }

    for model_key, entry in report.get("models", {}).items():
        metrics = entry.get("metrics", {})
        model_id = entry.get("model_id", model_key)
        is_mock = bool(entry.get("is_mock", False))

        if "overall" in metrics:
            rows.append(_row(model_key, model_id, is_mock, "overall", "all", metrics["overall"]))
        for diff, agg in metrics.get("by_difficulty", {}).items():
            rows.append(_row(model_key, model_id, is_mock, "difficulty", diff, agg))
        for src, agg in metrics.get("by_source", {}).items():
            rows.append(_row(model_key, model_id, is_mock, "source", src, agg))
        for ms, agg in metrics.get("by_missing_field_slice", {}).items():
            rows.append(_row(model_key, model_id, is_mock, "missing_field", ms, agg))

    with output_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_evaluation_markdown(
    report: dict[str, Any],
    output_md: Path,
    forgetting_report: dict[str, Any] | None = None,
    promotion_decision: dict[str, Any] | None = None,
) -> None:
    """Write a human-readable Markdown evaluation & forgetting audit report."""
    output_md.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = [
        f"# AegisAI Evaluation Report (`{report.get('split', 'val')}` split)",
        "",
        f"- **Records evaluated**: {report.get('num_records', 0)}",
        "",
        "## Overall Model Comparison",
        "",
        "| Model | Mock? | Schema Validity | Record EM (95% CI) | Line Item F1 | Numeric Consistency | Hallucination Rate | p95 Latency (ms) |",  # noqa: E501
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for model_key, entry in report.get("models", {}).items():
        m = entry["metrics"]
        ov = m["overall"]
        ci = m.get("confidence_intervals_95", {}).get("record_exact_match", [0.0, 0.0])
        lat_p95 = ov.get("latency_ms", {}).get("p95", 0.0)
        lines.append(
            f"| `{model_key}` | {entry.get('is_mock', False)} | "
            f"{ov['schema_validity']:.4f} | "
            f"{ov['record_exact_match']:.4f} [{ci[0]:.4f}, {ci[1]:.4f}] | "
            f"{ov['line_item_f1']:.4f} | "
            f"{ov['numeric_consistency_rate']:.4f} | "
            f"{ov['missing_field_hallucination_rate']:.4f} | "
            f"{lat_p95:.3f} |"
        )

    lines.extend(["", "## Challenge & Source Slices", ""])
    for model_key, entry in report.get("models", {}).items():
        by_src = entry["metrics"].get("by_source", {})
        if not by_src:
            continue
        lines.append(f"### `{model_key}`")
        for src_name, agg in by_src.items():
            lines.append(
                f"- `{src_name}` (n={agg.get('count', 0)}): "
                f"schema_validity={agg.get('schema_validity', 0.0):.4f}, "
                f"record_em={agg.get('record_exact_match', 0.0):.4f}, "
                f"line_item_f1={agg.get('line_item_f1', 0.0):.4f}"
            )
        lines.append("")

    if forgetting_report is not None:
        lines.extend(
            [
                "## General Benchmark Forgetting Audit",
                "",
                f"- **Backend**: `{forgetting_report.get('backend')}` "
                f"(is_mock={forgetting_report.get('is_mock')})",
                f"- **Max drop (pp)**: {forgetting_report.get('max_drop_pp')}",
                "",
                "| Task | n | Base Acc | Adapted Acc | Drop (pp) |",
                "|---|---:|---:|---:|---:|",
            ]
        )
        for task, t_res in forgetting_report.get("tasks", {}).items():
            lines.append(
                f"| `{task}` | {t_res['sample_size']} | "
                f"{t_res['base_accuracy']:.4f} | {t_res['adapted_accuracy']:.4f} | "
                f"{t_res['drop_pp']:.2f} |"
            )
        lines.append("")

    if promotion_decision is not None:
        lines.extend(
            [
                "## Registry Promotion Gate",
                "",
                f"- **Decision**: `{promotion_decision.get('status')}`",
            ]
        )
        for reason in promotion_decision.get("blocked_reasons", []):
            lines.append(f"- **Blocked reason**: {reason}")
        lines.append("")

    output_md.write_text("\n".join(lines), encoding="utf-8")
