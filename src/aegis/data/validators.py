"""Schema and semantic/arithmetic validators for extracted invoice records."""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from pydantic import ValidationError

from aegis.data.schemas import InvoiceExtraction, InvoiceStatus, WarningCode


@dataclass
class ValidationResult:
    """Result of validating raw model text against schema and arithmetic rules."""

    is_valid_json: bool
    is_schema_valid: bool
    is_semantically_consistent: bool
    parsed: InvoiceExtraction | None = None
    errors: list[str] = field(default_factory=list)
    detected_warnings: list[WarningCode] = field(default_factory=list)

    @property
    def is_acceptable(self) -> bool:
        return self.is_valid_json and self.is_schema_valid and self.is_semantically_consistent


def check_arithmetic_consistency(extraction: InvoiceExtraction) -> list[str]:
    """Verify line item totals and subtotal + tax == total when all fields exist."""
    errors: list[str] = []

    for idx, item in enumerate(extraction.line_items):
        expected_amount = round(item.quantity * item.unit_price_minor)
        if item.amount_minor != expected_amount:
            errors.append(
                f"line_item[{idx}] amount_minor={item.amount_minor} "
                f"!= quantity*unit_price={expected_amount}"
            )

    if extraction.line_items and extraction.subtotal_minor is not None:
        line_sum = sum(item.amount_minor for item in extraction.line_items)
        if line_sum != extraction.subtotal_minor:
            errors.append(
                f"sum(line_items)={line_sum} != subtotal_minor={extraction.subtotal_minor}"
            )

    if (
        extraction.subtotal_minor is not None
        and extraction.tax_minor is not None
        and extraction.total_minor is not None
    ):
        expected_total = extraction.subtotal_minor + extraction.tax_minor
        if expected_total != extraction.total_minor:
            errors.append(
                f"subtotal_minor({extraction.subtotal_minor}) + tax_minor({extraction.tax_minor}) "
                f"= {expected_total} != total_minor({extraction.total_minor})"
            )

    return errors


def validate_extraction_text(raw_output: str) -> ValidationResult:
    """Parse and validate model output JSON against InvoiceExtraction and arithmetic rules."""
    stripped = raw_output.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        stripped = "\n".join(lines).strip()

    try:
        payload = json.loads(stripped)
    except json.JSONDecodeError as exc:
        return ValidationResult(
            is_valid_json=False,
            is_schema_valid=False,
            is_semantically_consistent=False,
            errors=[f"Invalid JSON: {exc}"],
            detected_warnings=[WarningCode.SCHEMA_VALIDATION_FAILED],
        )

    try:
        parsed = InvoiceExtraction.model_validate(payload)
    except ValidationError as exc:
        return ValidationResult(
            is_valid_json=True,
            is_schema_valid=False,
            is_semantically_consistent=False,
            errors=[f"Schema validation error: {exc}"],
            detected_warnings=[WarningCode.SCHEMA_VALIDATION_FAILED],
        )

    arith_errors = check_arithmetic_consistency(parsed)
    detected_warnings = list(parsed.warnings)
    # If arithmetic mismatch exists and wasn't explicitly flagged, mark inconsistent
    if arith_errors:
        has_flag = (
            WarningCode.ARITHMETIC_MISMATCH in parsed.warnings
            or parsed.status == InvoiceStatus.INVALID
        )
        if not has_flag:
            return ValidationResult(
                is_valid_json=True,
                is_schema_valid=True,
                is_semantically_consistent=False,
                parsed=parsed,
                errors=arith_errors,
                detected_warnings=[*detected_warnings, WarningCode.ARITHMETIC_MISMATCH],
            )

    return ValidationResult(
        is_valid_json=True,
        is_schema_valid=True,
        is_semantically_consistent=True,
        parsed=parsed,
        errors=arith_errors,
        detected_warnings=detected_warnings,
    )
