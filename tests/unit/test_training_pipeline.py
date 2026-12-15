"""Unit and ML tests for Phase 2 teacher audit, assistant masking, and QLoRA config."""

from pathlib import Path

import pytest

from aegis.data.generator import generate_synthetic_records
from aegis.models.base import ModelAdapter, ModelRequest, ModelResponse, TokenUsage
from aegis.training.formatting import (
    IGNORE_INDEX,
    tokenize_and_mask_sample,
    verify_assistant_masking,
)
from aegis.training.qlora import QLoRAConfig, check_qlora_hardware, log_training_plan_to_mlflow
from aegis.training.teacher_audit import run_teacher_audit


class _ByteTokenizer:
    """Deterministic reversible byte-level tokenizer for CPU masking verification."""

    def encode(self, text: str, add_special_tokens: bool = False) -> list[int]:
        return list(text.encode("utf-8"))

    def decode(self, ids: list[int], skip_special_tokens: bool = True) -> str:
        return bytes(ids).decode("utf-8")


class _CorruptTeacher(ModelAdapter):
    model_id = "corrupt-teacher"
    model_revision = "rev-0"

    def generate(self, request: ModelRequest) -> ModelResponse:
        return ModelResponse(
            text='{"invoice_number":"WRONG","status":"ok","warnings":[]}',
            usage=TokenUsage(input_tokens=5, output_tokens=5),
            latency_ms=1.0,
            model_revision=self.model_revision,
            is_mock=True,
        )


def test_assistant_masking_and_truncation_guard() -> None:
    rec = generate_synthetic_records(num_synthetic=2, seed=42)[0]
    tok = _ByteTokenizer()
    sample = tokenize_and_mask_sample(rec, tok, max_seq_length=4096)
    report = verify_assistant_masking(sample, tok)

    assert report["masked_prompt_tokens"] > 0
    assert report["supervised_assistant_tokens"] > 0
    assert report["decoded_matches_target"] is True
    assert all(lbl == IGNORE_INDEX for lbl in sample.labels[: report["masked_prompt_tokens"]])

    with pytest.raises(ValueError, match="refusing to truncate"):
        tokenize_and_mask_sample(rec, tok, max_seq_length=20)


def test_teacher_audit_rejects_wrong_labels() -> None:
    records = generate_synthetic_records(num_synthetic=5, seed=42)
    audit = run_teacher_audit(records, _CorruptTeacher())
    assert audit.total_records == 5
    assert len(audit.accepted_records) == 0
    assert len(audit.rejected_example_ids) == 5
    assert audit.acceptance_rate == 0.0


def test_qlora_hardware_check_and_mlflow_logging(tmp_path: Path) -> None:
    hw = check_qlora_hardware()
    cfg = QLoRAConfig(output_dir=str(tmp_path / "ckpt"))
    run_id = log_training_plan_to_mlflow(
        cfg=cfg,
        dataset_hash="deadbeef",
        train_count=100,
        val_count=20,
        hardware=hw,
        tracking_uri=f"file:{tmp_path / 'mlruns'}",
    )
    assert len(run_id) > 0
    assert (tmp_path / "ckpt" / "qlora_config.json").exists()
