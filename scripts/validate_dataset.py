"""CLI script to validate dataset splits, check leakage, and emit an audit report."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import typer

from aegis.data.audit import audit_dataset_splits

app = typer.Typer(add_completion=False)


@app.command()
def main(
    data_dir: Annotated[Path, typer.Option("--data-dir")] = Path("data/processed"),
    output_json: Annotated[Path, typer.Option("--output-json")] = Path(
        "reports/dataset_audit.json"
    ),
) -> None:
    """Validate dataset integrity, frozen test checksums, and cross-split leakage."""
    report = audit_dataset_splits(data_dir=data_dir)
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

    md_lines = [
        "# AegisAI Dataset Validation & Leakage Audit",
        "",
        f"- **Dataset Hash**: `{report['manifest_dataset_hash']}`",
        f"- **Leakage Free**: `{report['leakage_free']}`",
        f"- **Total Issues**: `{report['total_issues']}`",
        f"- **Audit Passed**: `{report['passed']}`",
        "",
        "## Split Statistics",
        "",
        "| Split | Count | Prompt Chars (mean/max) | Output Chars (mean/max) | Checksum Match |",
        "|---|---:|---|---|---|",
    ]
    for s_name, st in report["split_stats"].items():
        p = st["prompt_chars"]
        o = st["output_chars"]
        chk = report["checksum_matches"].get(s_name, "n/a")
        md_lines.append(
            f"| `{s_name}` | {st['count']} | {p['mean']} / {p['max']} | "
            f"{o['mean']} / {o['max']} | {chk} |"
        )
    md_path = output_json.with_suffix(".md")
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    typer.echo(
        f"Dataset audit passed={report['passed']} "
        f"(leakage_free={report['leakage_free']}, issues={report['total_issues']})"
    )
    if not report["passed"]:
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
