"""Export train and val splits (never test) into chat-style SFT JSONL records."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import typer

from aegis.data.manifest import read_jsonl
from aegis.models.prompts import SYSTEM_PROMPT, build_extraction_prompt

app = typer.Typer(add_completion=False)


@app.command()
def main(
    data_dir: Annotated[Path, typer.Option("--data-dir")] = Path("data/processed"),
) -> None:
    """Convert train.jsonl and val.jsonl into chat-messages SFT JSONL files."""
    for split_name in ("train", "val"):
        src = data_dir / f"{split_name}.jsonl"
        if not src.exists():
            raise FileNotFoundError(f"Split file not found: {src}")
        records = read_jsonl(src)
        dst = data_dir / f"sft_{split_name}.jsonl"
        with dst.open("w", encoding="utf-8", newline="\n") as handle:
            for rec in records:
                row = {
                    "example_id": rec.example_id,
                    "template_group": rec.template_group,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": build_extraction_prompt(rec.raw_text)},
                        {
                            "role": "assistant",
                            "content": rec.expected_output.model_dump_json(),
                        },
                    ],
                }
                handle.write(json.dumps(row) + "\n")
        typer.echo(f"Wrote {len(records)} chat SFT records to {dst}")


if __name__ == "__main__":
    app()
