"""Unit tests for Phase 3 evaluation slices, forgetting audit, registry gate, and reports."""

from __future__ import annotations

import json
from pathlib import Path

from aegis.data.generator import generate_challenge_records, generate_synthetic_records
from aegis.evaluation.forgetting import GeneralBenchmarkConfig, run_general_benchmark_audit
from aegis.evaluation.metrics import evaluate_predictions
from aegis.evaluation.registry import RegistryArtifacts, evaluate_release_gate
from aegis.evaluation.reporting import write_evaluation_csv, write_evaluation_markdown
from aegis.models.base import ModelRequest
from aegis.models.rule_parser import RuleParserAdapter


def test_evaluate_predictions_includes_source_and_challenge_slices() -> None:
    synth = generate_synthetic_records(num_synthetic=4, seed=42)
    chal = generate_challenge_records(num_challenge=2, seed=42)
    records = synth + chal
    adapter = RuleParserAdapter()
    responses = [adapter.generate(ModelRequest(text=r.raw_text, seed=r.seed)) for r in records]
    report = evaluate_predictions(records, responses)
    assert "by_source" in report
    assert synth[0].source in report["by_source"]
    assert chal[0].source in report["by_source"]
    assert report["by_source"][synth[0].source]["count"] == 4
    assert report["by_source"][chal[0].source]["count"] == 2


def test_forgetting_audit_detects_drop_and_labels_mock() -> None:
    res = run_general_benchmark_audit(
        base_model_id="mock-base",
        adapted_model_id="mock-adapted",
        config=GeneralBenchmarkConfig(tasks=["gsm8k", "mmlu"], limit=10),
        base_overrides={"gsm8k": 0.70, "mmlu": 0.60},
        adapted_overrides={"gsm8k": 0.62, "mmlu": 0.59},
    )
    assert res["is_mock"] is True
    assert res["max_drop_pp"] == 8.0
    assert res["tasks"]["gsm8k"]["drop_pp"] == 8.0


def test_release_gate_blocks_failures_and_promotes_valid_candidate(tmp_path: Path) -> None:
    data_card = tmp_path / "data_card.md"
    model_card = tmp_path / "model_card.md"
    train_cfg = tmp_path / "train.yaml"
    eval_rep = tmp_path / "eval.json"
    for p in (data_card, model_card, train_cfg, eval_rep):
        p.write_text("ok", encoding="utf-8")

    artifacts = RegistryArtifacts(
        data_card_path=data_card,
        model_card_path=model_card,
        reproducible_config_path=train_cfg,
        evaluation_report_path=eval_rep,
        license_name="Apache-2.0",
        checkpoint_checksum="abc123",
    )
    baseline = {"overall": {"schema_validity": 0.90, "record_exact_match": 0.40}}
    strong_candidate = {"overall": {"schema_validity": 0.97, "record_exact_match": 0.52}}
    weak_candidate = {"overall": {"schema_validity": 0.92, "record_exact_match": 0.42}}

    ok_forgetting = {"max_drop_pp": 2.0}
    bad_forgetting = {"max_drop_pp": 7.5}

    promoted = evaluate_release_gate(
        baseline, strong_candidate, ok_forgetting, artifacts=artifacts, is_mock_candidate=False
    )
    assert promoted["promoted"] is True
    assert promoted["status"] == "promoted"

    blocked_mock = evaluate_release_gate(
        baseline, strong_candidate, ok_forgetting, artifacts=artifacts, is_mock_candidate=True
    )
    assert blocked_mock["promoted"] is False

    blocked_metrics = evaluate_release_gate(
        baseline, weak_candidate, bad_forgetting, artifacts=artifacts, is_mock_candidate=False
    )
    assert blocked_metrics["promoted"] is False
    assert len(blocked_metrics["blocked_reasons"]) >= 3


def test_csv_and_markdown_reporting(tmp_path: Path) -> None:
    records = generate_synthetic_records(num_synthetic=3, seed=7)
    adapter = RuleParserAdapter()
    responses = [adapter.generate(ModelRequest(text=r.raw_text, seed=r.seed)) for r in records]
    metrics = evaluate_predictions(records, responses)
    report = {
        "split": "val",
        "num_records": 3,
        "models": {
            "rule_parser": {
                "model_id": adapter.model_id,
                "model_revision": adapter.model_revision,
                "is_mock": False,
                "metrics": metrics,
            }
        },
    }
    csv_path = tmp_path / "eval.csv"
    md_path = tmp_path / "eval.md"
    write_evaluation_csv(report, csv_path)
    write_evaluation_markdown(
        report,
        md_path,
        forgetting_report={"backend": "mock", "is_mock": True, "max_drop_pp": 5.0, "tasks": {}},
        promotion_decision={"status": "blocked", "blocked_reasons": ["mock candidate"]},
    )
    assert csv_path.exists() and "rule_parser" in csv_path.read_text(encoding="utf-8")
    md_text = md_path.read_text(encoding="utf-8")
    assert "# AegisAI Evaluation Report" in md_text
    assert "Registry Promotion Gate" in md_text
    assert json.loads(json.dumps(report))["num_records"] == 3
