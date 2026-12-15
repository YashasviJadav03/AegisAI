"""Teacher response distillation audit on training records only."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any

from aegis.data.schemas import DatasetRecord
from aegis.data.validators import validate_extraction_text
from aegis.evaluation.metrics import evaluate_single
from aegis.models.base import ModelAdapter, ModelRequest
from aegis.models.prompts import SYSTEM_PROMPT


@dataclass
class TeacherAuditResult:
    """Summary and accepted/rejected records from teacher distillation audit."""

    teacher_model_id: str
    teacher_revision: str
    prompt_hash: str
    total_records: int
    accepted_records: list[DatasetRecord] = field(default_factory=list)
    rejected_example_ids: list[str] = field(default_factory=list)
    disagreements: list[dict[str, Any]] = field(default_factory=list)
    total_input_tokens: int = 0
    total_output_tokens: int = 0

    @property
    def acceptance_rate(self) -> float:
        if self.total_records == 0:
            return 0.0
        return round(len(self.accepted_records) / self.total_records, 4)


def run_teacher_audit(
    train_records: list[DatasetRecord],
    teacher: ModelAdapter,
) -> TeacherAuditResult:
    """Run teacher on training records only, comparing against deterministic ground truth."""
    prompt_hash = hashlib.sha256(SYSTEM_PROMPT.encode("utf-8")).hexdigest()[:16]
    result = TeacherAuditResult(
        teacher_model_id=teacher.model_id,
        teacher_revision=teacher.model_revision,
        prompt_hash=prompt_hash,
        total_records=len(train_records),
    )

    for rec in train_records:
        resp = teacher.generate(ModelRequest(text=rec.raw_text, seed=rec.seed))
        result.total_input_tokens += resp.usage.input_tokens
        result.total_output_tokens += resp.usage.output_tokens

        val = validate_extraction_text(resp.text)
        ev = evaluate_single(rec, resp)

        if val.is_acceptable and ev.record_exact_match:
            result.accepted_records.append(rec)
        else:
            result.rejected_example_ids.append(rec.example_id)
            result.disagreements.append(
                {
                    "example_id": rec.example_id,
                    "schema_valid": val.is_schema_valid,
                    "record_exact_match": ev.record_exact_match,
                    "errors": val.errors,
                    "expected": json.loads(rec.expected_output.model_dump_json()),
                }
            )

    return result
