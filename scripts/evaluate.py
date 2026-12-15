"""CLI script to evaluate baseline and model adapters on a dataset split."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any

import typer

from aegis.data.manifest import read_jsonl
from aegis.evaluation.metrics import evaluate_predictions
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
    config: Annotated[Path, typer.Option("--config")] = Path("configs/eval/baseline.yaml"),
    split: Annotated[str, typer.Option("--split")] = "val",
    data_dir: Annotated[Path, typer.Option("--data-dir")] = Path("data/processed"),
    adapters: Annotated[str, typer.Option("--adapters")] = "rule_parser,mock_small",
    output_json: Annotated[Path, typer.Option("--output-json")] = Path(
        "reports/baseline_val.json"
    ),
    allow_test_eval: Annotated[bool, typer.Option("--allow-test-eval")] = False,
) -> None:
    """Run evaluation on the specified split (defaults to val; test is frozen)."""
    if split == "test" and not allow_test_eval:
        raise typer.BadParameter(
            "Test split is frozen! Use --split val for iteration, or pass --allow-test-eval "
            "only during final Phase 7 evaluation."
        )

    split_path = data_dir / f"{split}.jsonl"
    if not split_path.exists():
        raise FileNotFoundError(f"Split file not found: {split_path}")

    records = read_jsonl(split_path)
    adapter_names = [a.strip() for a in adapters.split(",") if a.strip()]
    results: dict[str, Any] = {
        "split": split,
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

    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    typer.echo(f"Saved evaluation report to {output_json}")


if __name__ == "__main__":
    app()
