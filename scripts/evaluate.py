"""CLI script to evaluate baseline/model adapters, forgetting audit, and registry gate."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any

import typer

from aegis.config import load_yaml_config
from aegis.data.manifest import read_jsonl
from aegis.evaluation.forgetting import GeneralBenchmarkConfig, run_general_benchmark_audit
from aegis.evaluation.metrics import evaluate_predictions
from aegis.evaluation.registry import (
    RegistryArtifacts,
    compute_file_sha256,
    evaluate_release_gate,
    save_registry_decision,
)
from aegis.evaluation.reporting import write_evaluation_csv, write_evaluation_markdown
from aegis.models.base import ModelAdapter, ModelRequest
from aegis.models.mock import MockModelAdapter
from aegis.models.rule_parser import RuleParserAdapter
from aegis.models.transformers_adapter import TransformersAdapter

app = typer.Typer(add_completion=False)


def _get_adapter(name: str) -> ModelAdapter:
    if name == "rule_parser":
        return RuleParserAdapter()
    if name == "mock_small":
        return MockModelAdapter(model_id="mock-small-v1", model_revision="mock-small-0001")
    if name == "mock_teacher":
        return MockModelAdapter(model_id="mock-teacher-v1", model_revision="mock-teacher-0001")
    if name == "transformers_zero_shot":
        return TransformersAdapter(few_shot=False)
    if name == "transformers_few_shot":
        return TransformersAdapter(few_shot=True)
    raise typer.BadParameter(f"Unknown adapter '{name}'")


@app.command()
def main(
    config: Annotated[Path, typer.Option("--config")] = Path("configs/eval/default.yaml"),
    split: Annotated[str | None, typer.Option("--split")] = None,
    data_dir: Annotated[Path | None, typer.Option("--data-dir")] = None,
    adapters: Annotated[str | None, typer.Option("--adapters")] = None,
    output_json: Annotated[Path | None, typer.Option("--output-json")] = None,
    output_csv: Annotated[Path | None, typer.Option("--output-csv")] = None,
    output_md: Annotated[Path | None, typer.Option("--output-md")] = None,
    run_forgetting: Annotated[bool, typer.Option("--run-forgetting")] = True,
    check_promotion: Annotated[bool, typer.Option("--check-promotion")] = True,
    allow_test_eval: Annotated[bool, typer.Option("--allow-test-eval")] = False,
) -> None:
    """Run evaluation on the specified split (defaults to val; test is frozen)."""
    cfg: dict[str, Any] = load_yaml_config(config) if config.exists() else {}

    eff_split = split or str(cfg.get("split", "val"))
    eff_data_dir = data_dir or Path(cfg.get("data_dir", "data/processed"))
    if adapters is not None:
        adapter_names = [a.strip() for a in adapters.split(",") if a.strip()]
    else:
        raw_adapters = cfg.get("adapters", ["rule_parser", "mock_small"])
        adapter_names = [str(a).strip() for a in raw_adapters if str(a).strip()]
    eff_json = output_json or Path(cfg.get("output_json", "reports/eval_val.json"))
    eff_csv = output_csv or eff_json.with_suffix(".csv")
    eff_md = output_md or eff_json.with_suffix(".md")

    if eff_split == "test" and not allow_test_eval:
        raise typer.BadParameter(
            "Test split is frozen! Use --split val for iteration, or pass --allow-test-eval "
            "only during final Phase 7 evaluation."
        )

    split_path = eff_data_dir / f"{eff_split}.jsonl"
    if not split_path.exists():
        raise FileNotFoundError(f"Split file not found: {split_path}")

    records = read_jsonl(split_path)
    results: dict[str, Any] = {
        "split": eff_split,
        "num_records": len(records),
        "models": {},
    }

    for name in adapter_names:
        adapter = _get_adapter(name)
        responses = [
            adapter.generate(ModelRequest(text=rec.raw_text, seed=rec.seed))
            for rec in records
        ]
        metrics = evaluate_predictions(records, responses)
        results["models"][name] = {
            "model_id": adapter.model_id,
            "model_revision": adapter.model_revision,
            "is_mock": any(r.is_mock for r in responses),
            "metrics": metrics,
        }
        overall = metrics["overall"]
        typer.echo(
            f"[{name}] schema_validity={overall['schema_validity']} "
            f"record_em={overall['record_exact_match']} "
            f"line_item_f1={overall['line_item_f1']}"
        )

    forgetting_report: dict[str, Any] | None = None
    if run_forgetting:
        forgetting_report = run_general_benchmark_audit(
            base_model_id="mock-base-v1",
            adapted_model_id="mock-adapted-v1",
            config=GeneralBenchmarkConfig(),
        )
        results["forgetting_audit"] = forgetting_report

    eff_json.parent.mkdir(parents=True, exist_ok=True)
    eff_json.write_text(json.dumps(results, indent=2), encoding="utf-8")

    promotion_decision: dict[str, Any] | None = None
    if check_promotion and len(adapter_names) >= 2:
        base_key = adapter_names[0]
        cand_key = adapter_names[-1]
        train_cfg_path = Path("configs/train/default.yaml")
        checksum = compute_file_sha256(train_cfg_path) if train_cfg_path.exists() else ""
        promotion_decision = evaluate_release_gate(
            baseline_metrics=results["models"][base_key]["metrics"],
            candidate_metrics=results["models"][cand_key]["metrics"],
            forgetting_report=forgetting_report or {"max_drop_pp": 0.0},
            artifacts=RegistryArtifacts(
                evaluation_report_path=eff_json,
                checkpoint_checksum=checksum,
            ),
            is_mock_candidate=bool(results["models"][cand_key]["is_mock"]),
        )
        results["promotion_decision"] = promotion_decision
        eff_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
        save_registry_decision(promotion_decision, Path("reports/registry_promotion.json"))
        typer.echo(f"Registry promotion decision: {promotion_decision['status']}")

    write_evaluation_csv(results, eff_csv)
    write_evaluation_markdown(results, eff_md, forgetting_report, promotion_decision)
    typer.echo(f"Saved evaluation reports to {eff_json}, {eff_csv}, {eff_md}")


if __name__ == "__main__":
    app()
