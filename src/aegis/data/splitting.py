"""Deterministic deduplication and group-aware train/val/test splitting."""

from __future__ import annotations

import re
from collections import defaultdict

from aegis.data.schemas import DatasetRecord


def normalize_text(text: str) -> str:
    """Normalize whitespace and casing for exact-duplicate detection."""
    return re.sub(r"\s+", " ", text.strip().lower())


def _token_shingles(text: str, k: int = 3) -> set[tuple[str, ...]]:
    tokens = normalize_text(text).split()
    if len(tokens) < k:
        return {tuple(tokens)}
    return {tuple(tokens[i : i + k]) for i in range(len(tokens) - k + 1)}


def jaccard_similarity(a: set[tuple[str, ...]], b: set[tuple[str, ...]]) -> float:
    """Compute Jaccard similarity between two shingle sets."""
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def deduplicate_records(
    records: list[DatasetRecord],
    near_dup_threshold: float = 0.90,
) -> tuple[list[DatasetRecord], list[dict[str, str]]]:
    """Remove exact normalized duplicates and near-duplicates above threshold.

    Returns (kept_records, excluded_records_log).
    """
    seen_exact: set[str] = set()
    kept: list[DatasetRecord] = []
    kept_shingles: list[set[tuple[str, ...]]] = []
    excluded: list[dict[str, str]] = []

    for rec in records:
        norm = normalize_text(rec.raw_text)
        if norm in seen_exact:
            excluded.append({"example_id": rec.example_id, "reason": "exact_duplicate"})
            continue

        shingles = _token_shingles(norm, k=3)
        is_near_dup = False
        # Compare against same template_group or recent records for O(N) practical speed
        for prev_shingles in kept_shingles[-200:]:
            if jaccard_similarity(shingles, prev_shingles) >= near_dup_threshold:
                is_near_dup = True
                break

        if is_near_dup:
            excluded.append({"example_id": rec.example_id, "reason": "near_duplicate"})
            continue

        seen_exact.add(norm)
        kept.append(rec)
        kept_shingles.append(shingles)

    return kept, excluded


def group_split_records(
    records: list[DatasetRecord],
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
) -> dict[str, list[DatasetRecord]]:
    """Split records by template_group deterministically without any group leakage."""
    if abs((train_ratio + val_ratio + test_ratio) - 1.0) > 1e-6:
        raise ValueError("Split ratios must sum to 1.0")

    groups: dict[str, list[DatasetRecord]] = defaultdict(list)
    for rec in records:
        groups[rec.template_group].append(rec)

    # Sort groups deterministically by group name
    sorted_groups = sorted(groups.items(), key=lambda item: item[0])
    total = len(records)
    target_train = int(round(total * train_ratio))
    target_val = int(round(total * val_ratio))

    splits: dict[str, list[DatasetRecord]] = {"train": [], "val": [], "test": []}
    for _group_name, group_recs in sorted_groups:
        if len(splits["train"]) < target_train:
            splits["train"].extend(group_recs)
        elif len(splits["val"]) < target_val:
            splits["val"].extend(group_recs)
        else:
            splits["test"].extend(group_recs)

    return splits


def verify_no_split_leakage(splits: dict[str, list[DatasetRecord]]) -> None:
    """Raise AssertionError if any template_group or normalized raw_text crosses splits."""
    split_names = list(splits.keys())
    group_sets = {
        name: {r.template_group for r in recs} for name, recs in splits.items()
    }
    text_sets = {
        name: {normalize_text(r.raw_text) for r in recs} for name, recs in splits.items()
    }

    for i in range(len(split_names)):
        for j in range(i + 1, len(split_names)):
            a, b = split_names[i], split_names[j]
            group_overlap = group_sets[a] & group_sets[b]
            if group_overlap:
                raise AssertionError(
                    f"Group leakage between {a} and {b}: {sorted(group_overlap)}"
                )
            text_overlap = text_sets[a] & text_sets[b]
            if text_overlap:
                raise AssertionError(
                    f"Text leakage between {a} and {b}: {len(text_overlap)} overlapping texts"
                )
