"""CLI script to generate deterministic datasets, split, and freeze manifest."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import typer

from aegis.config import load_yaml_config
from aegis.data.generator import generate_challenge_records, generate_synthetic_records
from aegis.data.manifest import build_manifest, render_data_card, write_jsonl
from aegis.data.splitting import (
    deduplicate_records,
    group_split_records,
    verify_no_split_leakage,
)

app = typer.Typer(add_completion=False)


@app.command()
def main(
    config: Annotated[Path, typer.Option("--config")] = Path("configs/data/default.yaml"),
    data_card_out: Annotated[Path, typer.Option("--data-card")] = Path(
        "docs/data-card/data_card.md"
    ),
) -> None:
    """Generate, deduplicate, group-split, and freeze dataset manifest."""
    cfg = load_yaml_config(config)
    seed = int(cfg.get("seed", 42))
    gen_ver = str(cfg.get("generator_version", "1.0.0"))
    schema_ver = str(cfg.get("schema_version", "1.0.0"))
    num_syn = int(cfg.get("num_synthetic", 1800))
    num_chal = int(cfg.get("num_challenge", 120))
    out_dir = Path(cfg.get("output_dir", "data/processed"))
    ratios = cfg.get("split_ratios", {"train": 0.70, "val": 0.15, "test": 0.15})
    near_dup_thresh = float(cfg.get("near_dup_threshold", 0.90))

    synthetic = generate_synthetic_records(
        num_synthetic=num_syn, seed=seed, generator_version=gen_ver
    )
    challenge = generate_challenge_records(
        num_challenge=num_chal, seed=seed, generator_version=gen_ver
    )
    all_records = synthetic + challenge

    kept, excluded = deduplicate_records(all_records, near_dup_threshold=near_dup_thresh)
    splits = group_split_records(
        kept,
        train_ratio=float(ratios["train"]),
        val_ratio=float(ratios["val"]),
        test_ratio=float(ratios["test"]),
    )
    verify_no_split_leakage(splits)

    split_hashes: dict[str, str] = {}
    for split_name, recs in splits.items():
        split_hashes[split_name] = write_jsonl(recs, out_dir / f"{split_name}.jsonl")

    manifest = build_manifest(
        splits=splits,
        split_hashes=split_hashes,
        excluded_records=excluded,
        seed=seed,
        generator_version=gen_ver,
        schema_version=schema_ver,
    )

    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    data_card_out.parent.mkdir(parents=True, exist_ok=True)
    data_card_out.write_text(render_data_card(manifest), encoding="utf-8")

    typer.echo(
        f"Generated {sum(manifest['split_counts'].values())} records "
        f"(excluded {manifest['excluded_count']}). Dataset hash: {manifest['dataset_hash']}"
    )


if __name__ == "__main__":
    app()
