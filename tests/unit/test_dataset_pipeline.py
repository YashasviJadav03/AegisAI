"""Unit tests for Phase 1 dataset reproducibility, deduplication, splitting, and metrics."""

from pathlib import Path

from aegis.data.generator import generate_challenge_records, generate_synthetic_records
from aegis.data.manifest import build_manifest, write_jsonl
from aegis.data.splitting import (
    deduplicate_records,
    group_split_records,
    verify_no_split_leakage,
)
from aegis.evaluation.metrics import evaluate_predictions
from aegis.models.base import ModelRequest
from aegis.models.rule_parser import RuleParserAdapter


def test_dataset_reproducibility_and_no_split_leakage(tmp_path: Path) -> None:
    def _build(subdir: str) -> str:
        syn = generate_synthetic_records(num_synthetic=120, seed=42)
        chl = generate_challenge_records(num_challenge=20, seed=42)
        kept, excluded = deduplicate_records(syn + chl, near_dup_threshold=0.90)
        splits = group_split_records(kept, 0.70, 0.15, 0.15)
        verify_no_split_leakage(splits)
        hashes = {
            name: write_jsonl(recs, tmp_path / subdir / f"{name}.jsonl")
            for name, recs in splits.items()
        }
        manifest = build_manifest(
            splits=splits,
            split_hashes=hashes,
            excluded_records=excluded,
            seed=42,
            generator_version="1.0.0",
            schema_version="1.0.0",
        )
        return str(manifest["dataset_hash"])

    hash_a = _build("run_a")
    hash_b = _build("run_b")
    assert hash_a == hash_b


def test_rule_parser_and_evaluation_metrics() -> None:
    records = generate_synthetic_records(num_synthetic=30, seed=7)
    parser = RuleParserAdapter()
    responses = [parser.generate(ModelRequest(text=r.raw_text)) for r in records]
    report = evaluate_predictions(records, responses)
    assert report["overall"]["count"] == 30
    assert report["overall"]["schema_validity"] == 1.0
    assert 0.0 <= report["overall"]["record_exact_match"] <= 1.0
    assert "by_difficulty" in report
    assert "by_missing_field_slice" in report
