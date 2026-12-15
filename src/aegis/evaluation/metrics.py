"""Deterministic invoice extraction metrics, slice breakdowns, and group bootstrap CIs."""

from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass
from typing import Any

import numpy as np

from aegis.data.schemas import DatasetRecord, InvoiceExtraction, InvoiceStatus, LineItem
from aegis.data.validators import (
    ValidationResult,
    check_arithmetic_consistency,
    validate_extraction_text,
)
from aegis.models.base import ModelResponse

TRACKED_FIELDS = [
    "invoice_number",
    "issue_date",
    "currency",
    "vendor_name",
    "subtotal_minor",
    "tax_minor",
    "total_minor",
    "status",
]


def _norm_val(val: Any) -> Any:
    if val is None:
        return None
    if isinstance(val, str):
        return " ".join(val.strip().lower().split())
    if hasattr(val, "value"):
        return val.value
    if hasattr(val, "isoformat"):
        return val.isoformat()
    return val


def _item_key(item: LineItem) -> tuple[str, float, int, int]:
    return (
        " ".join(item.description.strip().lower().split()),
        float(item.quantity),
        int(item.unit_price_minor),
        int(item.amount_minor),
    )


def compute_line_item_f1(pred_items: list[LineItem], gold_items: list[LineItem]) -> float:
    """Deterministic multiset F1 over normalized line items."""
    if not pred_items and not gold_items:
        return 1.0
    if not pred_items or not gold_items:
        return 0.0

    pred_keys = [_item_key(x) for x in pred_items]
    gold_keys = [_item_key(x) for x in gold_items]
    gold_pool = list(gold_keys)
    tp = 0
    for pk in pred_keys:
        if pk in gold_pool:
            tp += 1
            gold_pool.remove(pk)
    precision = tp / len(pred_keys)
    recall = tp / len(gold_keys)
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


@dataclass
class ExampleEval:
    """Per-example evaluation outcome."""

    example_id: str
    template_group: str
    source: str
    difficulty: str
    has_missing_gold: bool
    schema_valid: bool
    record_exact_match: bool
    field_matches: dict[str, bool]
    line_item_f1: float
    numeric_consistent: bool
    hallucinated_missing: bool
    gold_abstained: bool
    pred_abstained: bool
    latency_ms: float
    input_tokens: int
    output_tokens: int


def evaluate_single(record: DatasetRecord, response: ModelResponse) -> ExampleEval:
    """Evaluate a single prediction against ground truth; invalid outputs count as failures."""
    gold = record.expected_output
    val_res: ValidationResult = validate_extraction_text(response.text)

    has_missing_gold = any(
        getattr(gold, f) is None
        for f in ("invoice_number", "issue_date", "currency", "vendor_name", "total_minor")
    )
    gold_abstained = gold.status in {
        InvoiceStatus.INSUFFICIENT_INFORMATION,
        InvoiceStatus.INVALID,
    }

    if not val_res.is_schema_valid or val_res.parsed is None:
        return ExampleEval(
            example_id=record.example_id,
            template_group=record.template_group,
            source=record.source,
            difficulty=record.difficulty,
            has_missing_gold=has_missing_gold,
            schema_valid=False,
            record_exact_match=False,
            field_matches={f: False for f in TRACKED_FIELDS},
            line_item_f1=0.0,
            numeric_consistent=False,
            hallucinated_missing=False,
            gold_abstained=gold_abstained,
            pred_abstained=False,
            latency_ms=response.latency_ms,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )

    pred: InvoiceExtraction = val_res.parsed
    field_matches: dict[str, bool] = {}
    for f in TRACKED_FIELDS:
        field_matches[f] = _norm_val(getattr(pred, f)) == _norm_val(getattr(gold, f))

    li_f1 = compute_line_item_f1(pred.line_items, gold.line_items)
    record_em = all(field_matches.values()) and abs(li_f1 - 1.0) < 1e-9

    arith_errors = check_arithmetic_consistency(pred)
    numeric_consistent = len(arith_errors) == 0 or pred.status == InvoiceStatus.INVALID

    hallucinated = any(
        getattr(gold, f) is None and getattr(pred, f) is not None
        for f in ("invoice_number", "issue_date", "currency", "vendor_name", "total_minor")
    )
    pred_abstained = pred.status in {
        InvoiceStatus.INSUFFICIENT_INFORMATION,
        InvoiceStatus.INVALID,
    }

    return ExampleEval(
        example_id=record.example_id,
        template_group=record.template_group,
        source=record.source,
        difficulty=record.difficulty,
        has_missing_gold=has_missing_gold,
        schema_valid=True,
        record_exact_match=record_em,
        field_matches=field_matches,
        line_item_f1=li_f1,
        numeric_consistent=numeric_consistent,
        hallucinated_missing=hallucinated,
        gold_abstained=gold_abstained,
        pred_abstained=pred_abstained,
        latency_ms=response.latency_ms,
        input_tokens=response.usage.input_tokens,
        output_tokens=response.usage.output_tokens,
    )


def _aggregate_evals(items: list[ExampleEval]) -> dict[str, Any]:
    n = len(items)
    if n == 0:
        return {"count": 0}

    per_field = {
        f: round(sum(1 for x in items if x.field_matches[f]) / n, 4) for f in TRACKED_FIELDS
    }
    macro_field_em = round(sum(per_field.values()) / len(TRACKED_FIELDS), 4)

    missing_gold_items = [x for x in items if x.has_missing_gold]
    hallucinated_cnt = sum(1 for x in missing_gold_items if x.hallucinated_missing)
    hallucination_rate = (
        round(hallucinated_cnt / len(missing_gold_items), 4)
        if missing_gold_items
        else 0.0
    )

    tp_abs = sum(1 for x in items if x.gold_abstained and x.pred_abstained)
    fp_abs = sum(1 for x in items if not x.gold_abstained and x.pred_abstained)
    fn_abs = sum(1 for x in items if x.gold_abstained and not x.pred_abstained)
    abs_prec = round(tp_abs / (tp_abs + fp_abs), 4) if (tp_abs + fp_abs) > 0 else 1.0
    abs_rec = round(tp_abs / (tp_abs + fn_abs), 4) if (tp_abs + fn_abs) > 0 else 1.0

    latencies = np.array([x.latency_ms for x in items], dtype=float)
    return {
        "count": n,
        "schema_validity": round(sum(1 for x in items if x.schema_valid) / n, 4),
        "record_exact_match": round(sum(1 for x in items if x.record_exact_match) / n, 4),
        "macro_field_exact_match": macro_field_em,
        "per_field_exact_match": per_field,
        "line_item_f1": round(sum(x.line_item_f1 for x in items) / n, 4),
        "numeric_consistency_rate": round(sum(1 for x in items if x.numeric_consistent) / n, 4),
        "missing_field_hallucination_rate": hallucination_rate,
        "abstention_precision": abs_prec,
        "abstention_recall": abs_rec,
        "latency_ms": {
            "mean": round(float(np.mean(latencies)), 3),
            "p50": round(float(np.percentile(latencies, 50)), 3),
            "p95": round(float(np.percentile(latencies, 95)), 3),
        },
        "token_usage": {
            "total_input_tokens": sum(x.input_tokens for x in items),
            "total_output_tokens": sum(x.output_tokens for x in items),
        },
    }


def bootstrap_group_ci(
    items: list[ExampleEval],
    metric_fn: Any,
    n_bootstrap: int = 500,
    seed: int = 42,
) -> tuple[float, float]:
    """Compute 95% bootstrap confidence interval resampling by template_group."""
    if not items:
        return (0.0, 0.0)
    by_group: dict[str, list[ExampleEval]] = defaultdict(list)
    for item in items:
        by_group[item.template_group].append(item)
    group_names = sorted(by_group.keys())
    if len(group_names) < 2:
        val = float(metric_fn(items))
        return (round(val, 4), round(val, 4))

    rng = random.Random(seed)
    stats: list[float] = []
    for _ in range(n_bootstrap):
        sampled_groups = [rng.choice(group_names) for _ in range(len(group_names))]
        sample: list[ExampleEval] = []
        for g in sampled_groups:
            sample.extend(by_group[g])
        stats.append(float(metric_fn(sample)))
    low, high = np.percentile(stats, [2.5, 97.5])
    return (round(float(low), 4), round(float(high), 4))


def evaluate_predictions(
    records: list[DatasetRecord],
    responses: list[ModelResponse],
    seed: int = 42,
) -> dict[str, Any]:
    """Evaluate a list of ModelResponse objects against DatasetRecord ground truth."""
    if len(records) != len(responses):
        raise ValueError("records and responses must have identical length")

    evals = [evaluate_single(r, resp) for r, resp in zip(records, responses, strict=True)]
    overall = _aggregate_evals(evals)

    by_difficulty: dict[str, Any] = {}
    for diff in sorted({e.difficulty for e in evals}):
        by_difficulty[diff] = _aggregate_evals([e for e in evals if e.difficulty == diff])

    by_missing = {
        "has_missing_fields": _aggregate_evals([e for e in evals if e.has_missing_gold]),
        "complete_fields": _aggregate_evals([e for e in evals if not e.has_missing_gold]),
    }
    by_source = {
        src: _aggregate_evals([e for e in evals if e.source == src])
        for src in sorted({e.source for e in evals})
    }

    ci_rem = bootstrap_group_ci(
        evals,
        lambda xs: sum(1 for x in xs if x.record_exact_match) / len(xs),
        seed=seed,
    )
    ci_sv = bootstrap_group_ci(
        evals,
        lambda xs: sum(1 for x in xs if x.schema_valid) / len(xs),
        seed=seed,
    )

    return {
        "overall": overall,
        "confidence_intervals_95": {
            "record_exact_match": list(ci_rem),
            "schema_validity": list(ci_sv),
        },
        "by_difficulty": by_difficulty,
        "by_missing_field_slice": by_missing,
        "by_source": by_source,
    }
