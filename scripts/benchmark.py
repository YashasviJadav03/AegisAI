"""CLI script to run inference concurrency benchmarks and save reports."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from aegis.config import load_yaml_config
from aegis.data.manifest import read_jsonl
from aegis.models.mock import MockModelAdapter
from aegis.models.rule_parser import RuleParserAdapter
from aegis.serving.benchmark import benchmark_adapter_concurrency, save_benchmark_report

app = typer.Typer(add_completion=False)


@app.command()
def main(
    config: Annotated[Path, typer.Option("--config")] = Path("configs/serve/default.yaml"),
    data_dir: Annotated[Path, typer.Option("--data-dir")] = Path("data/processed"),
    limit: Annotated[int, typer.Option("--limit")] = 40,
    output_json: Annotated[Path, typer.Option("--output-json")] = Path(
        "reports/benchmark_results.json"
    ),
) -> None:
    """Benchmark serving variants across concurrency 1, 4, 8, 16 on validation subset."""
    if config.exists():
        load_yaml_config(config)
    val_path = data_dir / "val.jsonl"
    if not val_path.exists():
        raise FileNotFoundError(f"Validation split not found at {val_path}")
    records = read_jsonl(val_path)[:limit]

    variants = [
        benchmark_adapter_concurrency(
            name="rule_parser_cpu",
            adapter=RuleParserAdapter(),
            records=records,
            concurrencies=[1, 4, 8, 16],
        ),
        benchmark_adapter_concurrency(
            name="mock_small_cpu",
            adapter=MockModelAdapter(model_id="mock-small-v1", model_revision="mock-small-0001"),
            records=records,
            concurrencies=[1, 4, 8, 16],
        ),
    ]
    report = {
        "config_path": str(config),
        "num_records": len(records),
        "note": "CPU-only mode; vLLM BF16/AWQ GPU variants require Linux CUDA environment.",
        "variants": variants,
    }
    md_path = output_json.with_suffix(".md")
    save_benchmark_report(report, output_json, md_path)
    typer.echo(f"Saved benchmark artifacts to {output_json} and {md_path}")


if __name__ == "__main__":
    app()
