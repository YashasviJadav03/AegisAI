"""Phase 7 final frozen test evaluation, ablations, and quality-cost Pareto report."""

from __future__ import annotations

import json
import pickle
from pathlib import Path
from typing import Annotated, Any

import numpy as np
import typer

from aegis.data.manifest import read_jsonl
from aegis.data.schemas import DatasetRecord
from aegis.evaluation.metrics import bootstrap_group_ci, evaluate_predictions, evaluate_single
from aegis.models.base import ModelRequest, ModelResponse
from aegis.models.mock import MockModelAdapter
from aegis.models.rule_parser import RuleParserAdapter
from aegis.routing.features import features_to_vector
from aegis.routing.policy import CandidateModelSpec, RoutingPolicy, route_and_execute

app = typer.Typer(add_completion=False)


def _eval_routed_policy(
    records: list[DatasetRecord],
    candidates: list[CandidateModelSpec],
    policy: RoutingPolicy,
    scorer: Any,
    use_validator_fallback: bool = True,
) -> dict[str, Any]:
    total_cost = 0.0
    responses: list[ModelResponse] = []
    eval_items = []
    abstentions = 0

    for rec in records:
        if use_validator_fallback:
            res = route_and_execute(rec.raw_text, candidates, policy, scorer, seed=rec.seed)
            total_cost += res.total_cost_usd
            if res.status == "abstained" or res.response is None:
                abstentions += 1
                resp = ModelResponse(
                    text="{}",
                    latency_ms=res.total_latency_ms,
                    model_id="abstained",
                    model_revision="abstained",
                    is_mock=True,
                )
            else:
                resp = res.response
        else:
            # Ablation without validator: pick highest-scored / cheapest eligible directly
            best = candidates[0]
            best_score = -1.0
            for c in candidates:
                from aegis.routing.features import extract_pre_inference_features

                feats = extract_pre_inference_features(rec.raw_text, model_idx=c.model_idx)
                sc = float(scorer(feats, c))
                if sc >= policy.quality_threshold:
                    best = c
                    break
                if sc > best_score:
                    best_score = sc
                    best = c
            resp = best.adapter.generate(ModelRequest(text=rec.raw_text, seed=rec.seed))
            total_cost += (
                (resp.usage.input_tokens / 1000.0) * best.cost_per_1k_input_tokens
                + (resp.usage.output_tokens / 1000.0) * best.cost_per_1k_output_tokens
            )
        responses.append(resp)
        eval_items.append(evaluate_single(rec, resp))

    metrics = evaluate_predictions(records, responses)
    ci_rem = bootstrap_group_ci(
        eval_items,
        lambda xs: sum(1 for x in xs if x.record_exact_match) / len(xs),
    )
    ov = metrics["overall"]
    return {
        "schema_validity": ov["schema_validity"],
        "record_exact_match": ov["record_exact_match"],
        "record_em_ci95": list(ci_rem),
        "line_item_f1": ov["line_item_f1"],
        "numeric_consistency_rate": ov["numeric_consistency_rate"],
        "abstention_rate": round(abstentions / max(1, len(records)), 4),
        "mean_cost_usd": round(total_cost / max(1, len(records)), 6),
        "total_cost_usd": round(total_cost, 6),
        "latency_p95_ms": ov["latency_ms"]["p95"],
        "is_mock_pool": any(r.is_mock for r in responses),
    }


def _write_pareto_svg(points: list[dict[str, Any]], svg_path: Path) -> None:
    """Render a clean quality-vs-cost Pareto scatter plot as standalone SVG."""
    w, h, pad = 640, 380, 60
    max_cost = max((p["mean_cost_usd"] for p in points), default=0.01) or 0.01
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<line x1="{pad}" y1="{h - pad}" x2="{w - pad}" y2="{h - pad}" stroke="#334155"/>',
        f'<line x1="{pad}" y1="{pad}" x2="{pad}" y2="{h - pad}" stroke="#334155"/>',
        f'<text x="{w // 2}" y="28" text-anchor="middle" font-family="sans-serif" font-size="14" '
        'font-weight="bold">Quality (Record EM) vs Mean Cost (USD) on Frozen Test</text>',
        f'<text x="{w // 2}" y="{h - 15}" text-anchor="middle" font-family="sans-serif" '
        'font-size="11">Mean Cost per Request (USD)</text>',
        f'<text x="18" y="{h // 2}" text-anchor="middle" font-family="sans-serif" '
        f'font-size="11" transform="rotate(-90 18 {h // 2})">Record Exact Match</text>',
    ]
    colors = ["#2563eb", "#16a34a", "#dc2626", "#9333ea", "#ea580c", "#0891b2"]
    for idx, pt in enumerate(points):
        x = pad + (pt["mean_cost_usd"] / max_cost) * (w - 2 * pad)
        y = (h - pad) - pt["record_exact_match"] * (h - 2 * pad)
        col = colors[idx % len(colors)]
        lines.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{col}"/>')
        lines.append(
            f'<text x="{x + 8:.1f}" y="{y + 4:.1f}" font-family="sans-serif" '
            f'font-size="10" fill="#0f172a">{pt["name"]}</text>'
        )
    lines.append("</svg>")
    svg_path.parent.mkdir(parents=True, exist_ok=True)
    svg_path.write_text("\n".join(lines), encoding="utf-8")


@app.command()
def main(
    data_dir: Annotated[Path, typer.Option("--data-dir")] = Path("data/processed"),
    bundle_path: Annotated[Path, typer.Option("--bundle-path")] = Path(
        "checkpoints/router/router_bundle.pkl"
    ),
    output_json: Annotated[Path, typer.Option("--output-json")] = Path(
        "reports/final_test_report.json"
    ),
) -> None:
    """Run frozen Phase 7 evaluation once on untouched test split."""
    test_path = data_dir / "test.jsonl"
    if not test_path.exists():
        raise FileNotFoundError(f"Test split not found: {test_path}")
    records = read_jsonl(test_path)

    with bundle_path.open("rb") as f:
        bundle = pickle.load(f)
    xgb_clf = bundle["xgb_classifier"]
    calibrator = bundle["calibrator"]
    tuned_thr = float(bundle.get("tuned_threshold", 0.5))

    small = CandidateModelSpec(
        name="mock-small",
        adapter=MockModelAdapter(model_id="mock-small-v1", model_revision="mock-small-0001"),
        cost_per_1k_input_tokens=0.0001,
        cost_per_1k_output_tokens=0.0002,
        base_latency_ms=40.0,
        model_idx=0,
    )
    rule = CandidateModelSpec(
        name="rule-parser",
        adapter=RuleParserAdapter(),
        cost_per_1k_input_tokens=0.0002,
        cost_per_1k_output_tokens=0.0004,
        base_latency_ms=60.0,
        model_idx=1,
    )
    teacher = CandidateModelSpec(
        name="mock-teacher",
        adapter=MockModelAdapter(model_id="mock-teacher-v1", model_revision="mock-teacher-0001"),
        cost_per_1k_input_tokens=0.0025,
        cost_per_1k_output_tokens=0.0100,
        base_latency_ms=250.0,
        model_idx=2,
    )
    pool = [small, rule, teacher]

    def _learned_scorer(feats: dict[str, float], spec: CandidateModelSpec) -> float:
        vec = np.array([features_to_vector(feats)], dtype=float)
        raw_p = float(xgb_clf.predict_proba(vec)[0, 1])
        return float(calibrator.predict([raw_p])[0])

    def _heuristic_scorer(feats: dict[str, float], spec: CandidateModelSpec) -> float:
        base = 0.72 - min(0.4, feats["char_length"] / 3000.0) - 0.15 * feats["missing_field_cue"]
        return max(0.05, min(0.95, base + 0.12 * spec.model_idx))

    systems = {
        "rule_parser": _eval_routed_policy(
            records, [rule], RoutingPolicy(quality_threshold=0.0), lambda f, s: 1.0
        ),
        "mock_small_base": _eval_routed_policy(
            records, [small], RoutingPolicy(quality_threshold=0.0), lambda f, s: 1.0
        ),
        "mock_teacher": _eval_routed_policy(
            records, [teacher], RoutingPolicy(quality_threshold=0.0), lambda f, s: 1.0
        ),
        "heuristic_router": _eval_routed_policy(
            records, pool, RoutingPolicy(quality_threshold=tuned_thr), _heuristic_scorer
        ),
        "learned_router": _eval_routed_policy(
            records, pool, RoutingPolicy(quality_threshold=tuned_thr), _learned_scorer
        ),
    }

    ablations = {
        "ablation_without_router": systems["mock_small_base"],
        "ablation_without_validator": _eval_routed_policy(
            records,
            pool,
            RoutingPolicy(quality_threshold=tuned_thr),
            _learned_scorer,
            use_validator_fallback=False,
        ),
        "ablation_without_specialized_model": _eval_routed_policy(
            records,
            [small, teacher],
            RoutingPolicy(quality_threshold=tuned_thr),
            _learned_scorer,
        ),
    }

    report = {
        "split": "test",
        "num_records": len(records),
        "tuned_threshold": tuned_thr,
        "systems": systems,
        "ablations": ablations,
        "limitations": [
            "CPU-only environment: base and teacher LLM slots use deterministic mock adapters; "
            "specialized slot uses RuleParserAdapter; GPU QLoRA weights not trained locally.",
        ],
    }

    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

    pareto_points = [
        {
            "name": name,
            "mean_cost_usd": vals["mean_cost_usd"],
            "record_exact_match": vals["record_exact_match"],
        }
        for name, vals in systems.items()
    ]
    svg_path = output_json.with_name("final_pareto.svg")
    _write_pareto_svg(pareto_points, svg_path)

    md_lines = [
        "# AegisAI Phase 7 Final Frozen Test Report",
        "",
        f"- **Test records**: {len(records)}",
        f"- **Frozen router threshold**: {tuned_thr}",
        "",
        "## System Comparison",
        "",
        "| System | Schema Validity | Record EM (95% CI) | Line Item F1 | Mean Cost (USD) | p95 Latency (ms) | Mock Pool? |",  # noqa: E501
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for name, vals in systems.items():
        ci = vals["record_em_ci95"]
        md_lines.append(
            f"| `{name}` | {vals['schema_validity']:.4f} | "
            f"{vals['record_exact_match']:.4f} [{ci[0]:.4f}, {ci[1]:.4f}] | "
            f"{vals['line_item_f1']:.4f} | {vals['mean_cost_usd']:.6f} | "
            f"{vals['latency_p95_ms']:.3f} | {vals['is_mock_pool']} |"
        )
    md_lines.extend(["", "## Ablations", ""])
    for name, vals in ablations.items():
        md_lines.append(
            f"- `{name}`: schema_validity={vals['schema_validity']:.4f}, "
            f"record_em={vals['record_exact_match']:.4f}, "
            f"mean_cost_usd={vals['mean_cost_usd']:.6f}"
        )
    md_lines.extend(
        [
            "",
            "## Pareto Plot",
            "",
            "See `reports/final_pareto.svg`.",
            "",
            "## Limitations",
            "",
            f"- {report['limitations'][0]}",
        ]
    )
    md_path = output_json.with_suffix(".md")
    md_path.write_text("\n".join(md_lines), encoding="utf-8")
    typer.echo(f"Saved final test report to {output_json}, {md_path}, {svg_path}")


if __name__ == "__main__":
    app()
