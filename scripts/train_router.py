"""CLI script to train, calibrate, and evaluate the learned router on val."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from aegis.config import load_yaml_config
from aegis.data.manifest import read_jsonl
from aegis.models.mock import MockModelAdapter
from aegis.models.rule_parser import RuleParserAdapter
from aegis.routing.policy import CandidateModelSpec
from aegis.routing.trainer import (
    build_routing_dataset,
    save_router_artifacts,
    train_and_evaluate_routers,
)

app = typer.Typer(add_completion=False)


def _default_candidates(cfg: dict) -> list[CandidateModelSpec]:
    raw = cfg.get("candidates", [])
    specs: list[CandidateModelSpec] = []
    adapters = [
        MockModelAdapter(model_id="mock-small-v1", model_revision="mock-small-0001"),
        RuleParserAdapter(),
        MockModelAdapter(model_id="mock-teacher-v1", model_revision="mock-teacher-0001"),
    ]
    for idx, item in enumerate(raw[:3]):
        adapter = adapters[idx] if idx < len(adapters) else adapters[-1]
        specs.append(
            CandidateModelSpec(
                name=str(item["name"]),
                adapter=adapter,
                cost_per_1k_input_tokens=float(item["cost_per_1k_input_tokens"]),
                cost_per_1k_output_tokens=float(item["cost_per_1k_output_tokens"]),
                base_latency_ms=float(item["base_latency_ms"]),
                model_idx=idx,
            )
        )
    return specs


@app.command()
def main(
    config: Annotated[Path, typer.Option("--config")] = Path("configs/router/default.yaml"),
    data_dir: Annotated[Path, typer.Option("--data-dir")] = Path("data/processed"),
    report_out: Annotated[Path, typer.Option("--report-out")] = Path(
        "reports/router_eval_val.json"
    ),
    bundle_out: Annotated[Path, typer.Option("--bundle-out")] = Path(
        "checkpoints/router/router_bundle.pkl"
    ),
) -> None:
    """Train heuristic/logistic/XGBoost routers on train and calibrate/evaluate on val."""
    cfg = load_yaml_config(config)
    seed = int(cfg.get("seed", 42))
    candidates = _default_candidates(cfg)

    train_records = read_jsonl(data_dir / "train.jsonl")
    val_records = read_jsonl(data_dir / "val.jsonl")

    train_rows = build_routing_dataset(train_records, candidates)
    val_rows = build_routing_dataset(val_records, candidates)

    report, bundle = train_and_evaluate_routers(
        train_rows=train_rows,
        val_rows=val_rows,
        val_records=val_records,
        candidates=candidates,
        seed=seed,
    )
    save_router_artifacts(report, bundle, report_out, bundle_out)
    xgb_cal = report["classifier_comparison"]["xgboost_calibrated"]
    typer.echo(
        f"Router trained (threshold={report['tuned_threshold']}): "
        f"xgb_cal_brier={xgb_cal['brier_score']}, auroc={xgb_cal['auroc']}"
    )
    typer.echo(f"Saved router report to {report_out} and bundle to {bundle_out}")


if __name__ == "__main__":
    app()
