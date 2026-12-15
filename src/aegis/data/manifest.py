"""Dataset serialization, SHA-256 manifest freezing, and data card generation."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

from aegis.data.schemas import DatasetRecord


def write_jsonl(records: list[DatasetRecord], path: Path) -> str:
    """Write DatasetRecord list to JSONL and return its SHA-256 hex digest."""
    path.parent.mkdir(parents=True, exist_ok=True)
    hasher = hashlib.sha256()
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for rec in records:
            line = json.dumps(rec.model_dump(mode="json"), sort_keys=True) + "\n"
            handle.write(line)
            hasher.update(line.encode("utf-8"))
    return hasher.hexdigest()


def read_jsonl(path: Path) -> list[DatasetRecord]:
    """Load DatasetRecord list from a JSONL file."""
    records: list[DatasetRecord] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                records.append(DatasetRecord.model_validate_json(line))
    return records


def build_manifest(
    splits: dict[str, list[DatasetRecord]],
    split_hashes: dict[str, str],
    excluded_records: list[dict[str, str]],
    seed: int,
    generator_version: str,
    schema_version: str,
) -> dict[str, Any]:
    """Build a frozen dataset manifest with split counts, difficulty distribution, and test IDs."""
    difficulty_dist: dict[str, dict[str, int]] = {}
    for split_name, recs in splits.items():
        difficulty_dist[split_name] = dict(Counter(r.difficulty for r in recs))

    test_ids = [r.example_id for r in splits.get("test", [])]
    combined_hash_input = "|".join(f"{k}:{split_hashes[k]}" for k in sorted(split_hashes))
    dataset_hash = hashlib.sha256(combined_hash_input.encode("utf-8")).hexdigest()

    return {
        "dataset_hash": dataset_hash,
        "seed": seed,
        "generator_version": generator_version,
        "schema_version": schema_version,
        "split_counts": {k: len(v) for k, v in splits.items()},
        "split_hashes": split_hashes,
        "difficulty_distribution": difficulty_dist,
        "excluded_count": len(excluded_records),
        "frozen_test_ids_count": len(test_ids),
        "frozen_test_ids_sha256": hashlib.sha256(
            "\n".join(test_ids).encode("utf-8")
        ).hexdigest(),
    }


def render_data_card(manifest: dict[str, Any]) -> str:
    """Render a markdown Data Card from a dataset manifest."""
    lines = [
        "# AegisAI Dataset Card",
        "",
        f"- **Dataset Hash (SHA-256)**: `{manifest['dataset_hash']}`",
        f"- **Generator Version**: `{manifest['generator_version']}`",
        f"- **Schema Version**: `{manifest['schema_version']}`",
        f"- **Seed**: `{manifest['seed']}`",
        "- **License**: `Apache-2.0` (100% synthetic & authored fictional invoices)",
        f"- **Excluded Records (dedup/near-dup)**: `{manifest['excluded_count']}`",
        "",
        "## Split Counts",
    ]
    for split_name, count in manifest["split_counts"].items():
        digest = manifest["split_hashes"][split_name][:16]
        lines.append(f"- `{split_name}`: {count} (sha256: `{digest}...`)")

    lines.append("")
    lines.append("## Difficulty Distribution")
    for split_name, dist in manifest["difficulty_distribution"].items():
        lines.append(f"- `{split_name}`: {dist}")

    test_digest = manifest["frozen_test_ids_sha256"][:16]
    test_count = manifest["frozen_test_ids_count"]
    lines.extend(
        [
            "",
            "## Leakage & Freeze Policy",
            "- Splits are strictly grouped by `template_group` prior to augmentation.",
            "- Zero group overlap and zero normalized-text overlap enforced.",
            f"- Test split ({test_count} records) is frozen; IDs digest: `{test_digest}...`.",
        ]
    )
    return "\n".join(lines) + "\n"
