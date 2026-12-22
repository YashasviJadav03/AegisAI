"""Unit tests for Phase 1 dataset validation, leakage audit, and SFT formatting."""

from __future__ import annotations

from pathlib import Path

from aegis.data.audit import audit_dataset_splits
from aegis.data.generator import generate_synthetic_records
from aegis.data.manifest import write_jsonl


def test_dataset_audit_passes_on_clean_splits(tmp_path: Path) -> None:
    recs = generate_synthetic_records(num_synthetic=12, seed=42)
    # Assign distinct template groups so no group leakage occurs
    for i, r in enumerate(recs):
        r.template_group = f"grp_{i}"
    write_jsonl(recs[:6], tmp_path / "train.jsonl")
    write_jsonl(recs[6:9], tmp_path / "val.jsonl")
    write_jsonl(recs[9:], tmp_path / "test.jsonl")

    report = audit_dataset_splits(data_dir=tmp_path)
    assert report["passed"] is True
    assert report["leakage_free"] is True
    assert report["total_issues"] == 0


def test_dataset_audit_detects_leakage_and_duplicate_ids(tmp_path: Path) -> None:
    recs = generate_synthetic_records(num_synthetic=4, seed=7)
    recs[1].example_id = recs[0].example_id  # duplicate ID
    recs[1].raw_text = recs[0].raw_text  # cross-split text duplicate
    write_jsonl(recs[:1], tmp_path / "train.jsonl")
    write_jsonl(recs[1:2], tmp_path / "val.jsonl")
    write_jsonl(recs[2:], tmp_path / "test.jsonl")

    report = audit_dataset_splits(data_dir=tmp_path)
    assert report["passed"] is False
    assert report["leakage_free"] is False
    assert report["total_issues"] >= 2
