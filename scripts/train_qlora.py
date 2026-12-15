"""CLI script for teacher audit and QLoRA SFT training (with CPU training-ready fallback)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import typer

from aegis.config import load_yaml_config
from aegis.data.manifest import read_jsonl
from aegis.models.mock import MockModelAdapter
from aegis.training.qlora import QLoRAConfig, run_qlora_training
from aegis.training.teacher_audit import run_teacher_audit

app = typer.Typer(add_completion=False)


@app.command()
def main(
    config: Annotated[Path, typer.Option("--config")] = Path("configs/train/default.yaml"),
    data_dir: Annotated[Path, typer.Option("--data-dir")] = Path("data/processed"),
    smoke_test: Annotated[bool, typer.Option("--smoke-test")] = False,
    audit_teacher: Annotated[bool, typer.Option("--audit-teacher")] = True,
) -> None:
    """Run teacher audit on train split and execute QLoRA training (or training-ready check)."""
    raw_cfg = load_yaml_config(config)
    qlora_cfg = QLoRAConfig.model_validate(raw_cfg)

    manifest_path = data_dir / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(
            f"Manifest not found at {manifest_path}; run generate_data.py first"
        )
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    dataset_hash = str(manifest["dataset_hash"])

    train_path = data_dir / "train.jsonl"
    val_path = data_dir / "val.jsonl"

    if audit_teacher:
        train_records = read_jsonl(train_path)
        teacher = MockModelAdapter(model_id="mock-teacher-v1", model_revision="mock-teacher-0001")
        audit = run_teacher_audit(train_records, teacher)
        report_path = Path("reports/teacher_audit_train.json")
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            json.dumps(
                {
                    "teacher_model_id": audit.teacher_model_id,
                    "teacher_revision": audit.teacher_revision,
                    "prompt_hash": audit.prompt_hash,
                    "total_records": audit.total_records,
                    "accepted_count": len(audit.accepted_records),
                    "rejected_count": len(audit.rejected_example_ids),
                    "acceptance_rate": audit.acceptance_rate,
                    "total_input_tokens": audit.total_input_tokens,
                    "total_output_tokens": audit.total_output_tokens,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        typer.echo(
            f"Teacher audit (train only): accepted={len(audit.accepted_records)}/"
            f"{audit.total_records} (rate={audit.acceptance_rate})"
        )

    outcome = run_qlora_training(
        cfg=qlora_cfg,
        train_jsonl=train_path,
        val_jsonl=val_path,
        dataset_hash=dataset_hash,
        smoke_test=smoke_test,
    )
    Path("reports/train_status.json").write_text(json.dumps(outcome, indent=2), encoding="utf-8")
    typer.echo(
        f"QLoRA training outcome: {outcome['status']} "
        f"(mlflow_run_id={outcome['mlflow_run_id']})"
    )


if __name__ == "__main__":
    app()
