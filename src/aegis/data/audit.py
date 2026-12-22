"""Comprehensive dataset validation, leakage audit, and statistics reporting."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

from aegis.data.manifest import read_jsonl
from aegis.data.schemas import DatasetRecord
from aegis.data.splitting import normalize_text, verify_no_split_leakage
from aegis.data.validators import check_arithmetic_consistency


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def audit_dataset_splits(
    data_dir: Path = Path("data/processed"),
    max_prompt_chars: int = 12000,
) -> dict[str, Any]:
    """Validate schemas, check cross-split leakage, and compute split statistics."""
    manifest_path = data_dir / "manifest.json"
    manifest = (
        json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest_path.exists()
        else None
    )

    splits: dict[str, list[DatasetRecord]] = {}
    issues: list[dict[str, str]] = []
    seen_ids: dict[str, str] = {}
    split_stats: dict[str, Any] = {}
    checksum_matches: dict[str, bool] = {}

    for split_name in ("train", "val", "test"):
        split_path = data_dir / f"{split_name}.jsonl"
        if not split_path.exists():
            issues.append({"split": split_name, "issue": "missing_split_file"})
            continue

        recs = read_jsonl(split_path)
        splits[split_name] = recs

        if manifest and "split_hashes" in manifest and split_name in manifest["split_hashes"]:
            actual_sha = _file_sha256(split_path)
            expected_sha = manifest["split_hashes"][split_name]
            checksum_matches[split_name] = actual_sha == expected_sha
            if actual_sha != expected_sha:
                issues.append(
                    {
                        "split": split_name,
                        "issue": f"checksum_mismatch: expected {expected_sha}, got {actual_sha}",
                    }
                )

        prompt_lens: list[int] = []
        output_lens: list[int] = []
        status_counts: Counter[str] = Counter()
        source_counts: Counter[str] = Counter()
        diff_counts: Counter[str] = Counter()

        for rec in recs:
            if rec.example_id in seen_ids:
                issues.append(
                    {
                        "split": split_name,
                        "example_id": rec.example_id,
                        "issue": f"duplicate_id_also_in_{seen_ids[rec.example_id]}",
                    }
                )
            else:
                seen_ids[rec.example_id] = split_name

            if not rec.raw_text.strip():
                issues.append(
                    {"split": split_name, "example_id": rec.example_id, "issue": "empty_prompt"}
                )
            if len(rec.raw_text) > max_prompt_chars:
                issues.append(
                    {
                        "split": split_name,
                        "example_id": rec.example_id,
                        "issue": "prompt_exceeds_max_chars",
                    }
                )

            out_json = rec.expected_output.model_dump_json()
            if out_json in rec.raw_text:
                issues.append(
                    {
                        "split": split_name,
                        "example_id": rec.example_id,
                        "issue": "label_leakage_in_prompt",
                    }
                )

            if rec.expected_output.status.value == "ok":
                arith_errs = check_arithmetic_consistency(rec.expected_output)
                if arith_errs:
                    issues.append(
                        {
                            "split": split_name,
                            "example_id": rec.example_id,
                            "issue": f"arithmetic_inconsistency: {arith_errs}",
                        }
                    )

            prompt_lens.append(len(rec.raw_text))
            output_lens.append(len(out_json))
            status_counts[rec.expected_output.status.value] += 1
            source_counts[rec.source] += 1
            diff_counts[rec.difficulty] += 1

        p_arr = np.array(prompt_lens or [0], dtype=float)
        o_arr = np.array(output_lens or [0], dtype=float)
        split_stats[split_name] = {
            "count": len(recs),
            "status_distribution": dict(status_counts),
            "source_distribution": dict(source_counts),
            "difficulty_distribution": dict(diff_counts),
            "prompt_chars": {
                "min": int(np.min(p_arr)),
                "mean": round(float(np.mean(p_arr)), 1),
                "p95": int(np.percentile(p_arr, 95)),
                "max": int(np.max(p_arr)),
            },
            "output_chars": {
                "min": int(np.min(o_arr)),
                "mean": round(float(np.mean(o_arr)), 1),
                "p95": int(np.percentile(o_arr, 95)),
                "max": int(np.max(o_arr)),
            },
        }

    leakage_passed = True
    try:
        if len(splits) >= 2:
            verify_no_split_leakage(splits)
    except AssertionError as exc:
        leakage_passed = False
        issues.append({"split": "cross_split", "issue": str(exc)})

    # Also check exact normalized duplicates within each split
    for s_name, recs in splits.items():
        norms = [normalize_text(r.raw_text) for r in recs]
        if len(norms) != len(set(norms)):
            issues.append({"split": s_name, "issue": "intra_split_normalized_duplicates"})

    return {
        "data_dir": str(data_dir),
        "manifest_dataset_hash": manifest.get("dataset_hash") if manifest else None,
        "checksum_matches": checksum_matches,
        "leakage_free": leakage_passed,
        "total_issues": len(issues),
        "issues": issues[:50],
        "split_stats": split_stats,
        "passed": len(issues) == 0 and leakage_passed,
    }
