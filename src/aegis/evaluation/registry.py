"""Model registry promotion checks and release-gate enforcement."""

from __future__ import annotations

import hashlib
import json
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel


class ModelLifecycleState(str, Enum):
    """Registry lifecycle states per MLOps governance."""

    EXPERIMENTAL = "experimental"
    VALIDATED = "validated"
    APPROVED = "approved"
    DEPRECATED = "deprecated"


class ReleaseGateThresholds(BaseModel):
    """Thresholds from SPEC.md #09 for promoting an adapted checkpoint."""

    min_schema_validity: float = 0.95
    min_record_em_improvement_pp: float = 5.0
    max_general_drop_pp: float = 5.0


class RegistryArtifacts(BaseModel):
    """Required provenance artifacts for checkpoint registration."""

    data_card_path: Path = Path("docs/data-card/data_card.md")
    model_card_path: Path = Path("docs/model-card/model_card.md")
    license_name: str = "Apache-2.0"
    reproducible_config_path: Path = Path("configs/train/default.yaml")
    evaluation_report_path: Path = Path("reports/eval_val.json")
    checkpoint_checksum: str = ""


def compute_file_sha256(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def evaluate_release_gate(
    baseline_metrics: dict[str, Any],
    candidate_metrics: dict[str, Any],
    forgetting_report: dict[str, Any],
    artifacts: RegistryArtifacts | None = None,
    thresholds: ReleaseGateThresholds | None = None,
    is_mock_candidate: bool = False,
) -> dict[str, Any]:
    """Evaluate whether a candidate model passes all release & artifact gates."""
    thr = thresholds or ReleaseGateThresholds()
    art = artifacts or RegistryArtifacts()

    cand_overall = candidate_metrics.get("overall", {})
    base_overall = baseline_metrics.get("overall", {})

    schema_validity = float(cand_overall.get("schema_validity", 0.0))
    cand_rem = float(cand_overall.get("record_exact_match", 0.0))
    base_rem = float(base_overall.get("record_exact_match", 0.0))
    rem_improvement_pp = round((cand_rem - base_rem) * 100.0, 2)
    max_drop_pp = float(forgetting_report.get("max_drop_pp", 0.0))

    blocked_reasons: list[str] = []
    if is_mock_candidate:
        blocked_reasons.append(
            "Candidate evaluation used mock adapter (no real fine-tuned GPU checkpoint)."
        )
    if schema_validity < thr.min_schema_validity:
        blocked_reasons.append(
            f"schema_validity {schema_validity:.4f} < {thr.min_schema_validity:.4f}"
        )
    if rem_improvement_pp < thr.min_record_em_improvement_pp:
        blocked_reasons.append(
            f"record_exact_match improvement {rem_improvement_pp:.2f}pp "
            f"< {thr.min_record_em_improvement_pp:.2f}pp"
        )
    if max_drop_pp > thr.max_general_drop_pp:
        blocked_reasons.append(
            f"general benchmark drop {max_drop_pp:.2f}pp > {thr.max_general_drop_pp:.2f}pp"
        )

    missing_artifacts: list[str] = []
    for label, p in (
        ("data_card_path", art.data_card_path),
        ("model_card_path", art.model_card_path),
        ("reproducible_config_path", art.reproducible_config_path),
        ("evaluation_report_path", art.evaluation_report_path),
    ):
        if not p.exists():
            missing_artifacts.append(f"{label}: {p}")
    if not art.license_name.strip():
        missing_artifacts.append("license_name is empty")
    if not art.checkpoint_checksum.strip():
        missing_artifacts.append("checkpoint_checksum is empty")

    if missing_artifacts:
        blocked_reasons.append(f"Missing registry artifacts: {', '.join(missing_artifacts)}")

    promoted = len(blocked_reasons) == 0
    return {
        "promoted": promoted,
        "status": "promoted" if promoted else "blocked",
        "checks": {
            "schema_validity": schema_validity,
            "min_schema_validity": thr.min_schema_validity,
            "record_em_improvement_pp": rem_improvement_pp,
            "min_record_em_improvement_pp": thr.min_record_em_improvement_pp,
            "general_max_drop_pp": max_drop_pp,
            "max_general_drop_pp": thr.max_general_drop_pp,
            "artifacts_complete": len(missing_artifacts) == 0,
            "is_mock_candidate": is_mock_candidate,
        },
        "blocked_reasons": blocked_reasons,
        "artifacts": {
            "data_card_path": str(art.data_card_path),
            "model_card_path": str(art.model_card_path),
            "reproducible_config_path": str(art.reproducible_config_path),
            "evaluation_report_path": str(art.evaluation_report_path),
            "license_name": art.license_name,
            "checkpoint_checksum": art.checkpoint_checksum,
        },
    }


def save_registry_decision(decision: dict[str, Any], output_path: Path) -> None:
    """Write registry promotion decision to disk."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(decision, indent=2), encoding="utf-8")
