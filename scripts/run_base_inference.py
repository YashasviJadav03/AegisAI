"""CLI script to run genuine pretrained base model inference on frozen evaluation split."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any

import typer

from aegis.data.manifest import read_jsonl
from aegis.evaluation.metrics import evaluate_predictions
from aegis.models.base import ModelRequest
from aegis.models.transformers_adapter import TransformersAdapter

app = typer.Typer(add_completion=False)


@app.command()
def main(
    model_id: Annotated[str, typer.Option("--model-id")] = "Qwen/Qwen2.5-0.5B-Instruct",
    revision: Annotated[str, typer.Option("--revision")] = "main",
    split: Annotated[str, typer.Option("--split")] = "test",
    data_dir: Annotated[Path, typer.Option("--data-dir")] = Path("data/processed"),
    limit: Annotated[int, typer.Option("--limit")] = 15,
    max_tokens: Annotated[int, typer.Option("--max-tokens")] = 256,
    few_shot: Annotated[bool, typer.Option("--few-shot")] = False,
    output_json: Annotated[Path, typer.Option("--output-json")] = Path(
        "reports/base_model_eval.json"
    ),
    allow_test_eval: Annotated[bool, typer.Option("--allow-test-eval")] = True,
) -> None:
    """Run genuine Transformers base model inference and record raw predictions & provenance."""
    if split == "test" and not allow_test_eval:
        raise typer.BadParameter("Pass --allow-test-eval to evaluate on test split.")

    split_path = data_dir / f"{split}.jsonl"
    if not split_path.exists():
        raise FileNotFoundError(f"Split file not found: {split_path}")

    records = read_jsonl(split_path)
    if limit > 0:
        records = records[:limit]

    adapter = TransformersAdapter(
        model_id=model_id,
        model_revision=revision,
        few_shot=few_shot,
    )

    requests = [
        ModelRequest(text=rec.raw_text, max_tokens=max_tokens, temperature=0.0, seed=rec.seed)
        for rec in records
    ]
    responses = adapter.generate_batch(requests)
    metrics = evaluate_predictions(records, responses)

    raw_predictions: list[dict[str, Any]] = []
    for rec, resp in zip(records, responses, strict=True):
        raw_predictions.append(
            {
                "example_id": rec.example_id,
                "difficulty": rec.difficulty,
                "raw_prediction": resp.text,
                "reference_output": rec.expected_output.model_dump(mode="json"),
                "latency_ms": resp.latency_ms,
                "input_tokens": resp.usage.input_tokens,
                "output_tokens": resp.usage.output_tokens,
            }
        )

    provenance = responses[0].provenance.model_dump(mode="json") if responses else {}
    report = {
        "experiment_id": "E1_base_model_zero_shot" if not few_shot else "E1_base_model_few_shot",
        "split": split,
        "num_evaluated": len(records),
        "provenance": provenance,
        "metrics": metrics,
        "raw_predictions": raw_predictions,
    }

    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    ov = metrics["overall"]
    typer.echo(
        f"[{model_id}] n={len(records)} backend={provenance.get('backend')} "
        f"schema_validity={ov['schema_validity']} record_em={ov['record_exact_match']} "
        f"p95_ms={ov['latency_ms']['p95']}"
    )


if __name__ == "__main__":
    app()
