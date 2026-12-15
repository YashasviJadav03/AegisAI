"""Unit tests for Phase 1 schema and arithmetic validators."""

from aegis.data.schemas import InvoiceStatus, WarningCode
from aegis.data.validators import validate_extraction_text


def test_validator_accepts_valid_json_and_arithmetic() -> None:
    payload = (
        '{"invoice_number":"INV-101","issue_date":"2026-01-15","currency":"USD",'
        '"vendor_name":"Demo Supplies","line_items":[{"description":"pens","quantity":2,'
        '"unit_price_minor":150,"amount_minor":300}],"subtotal_minor":300,"tax_minor":30,'
        '"total_minor":330,"status":"ok","warnings":[]}'
    )
    res = validate_extraction_text(payload)
    assert res.is_acceptable is True
    assert res.parsed is not None
    assert res.parsed.total_minor == 330


def test_validator_rejects_malformed_json() -> None:
    res = validate_extraction_text("{bad json")
    assert res.is_valid_json is False
    assert res.is_acceptable is False
    assert WarningCode.SCHEMA_VALIDATION_FAILED in res.detected_warnings


def test_validator_flags_unreported_arithmetic_mismatch() -> None:
    payload = (
        '{"invoice_number":"INV-102","issue_date":null,"currency":"USD",'
        '"vendor_name":"Demo","line_items":[],"subtotal_minor":300,"tax_minor":30,'
        '"total_minor":999,"status":"ok","warnings":[]}'
    )
    res = validate_extraction_text(payload)
    assert res.is_schema_valid is True
    assert res.is_semantically_consistent is False
    assert WarningCode.ARITHMETIC_MISMATCH in res.detected_warnings


def test_validator_allows_explicitly_flagged_invalid_arithmetic() -> None:
    payload = (
        '{"invoice_number":"INV-103","issue_date":null,"currency":"USD",'
        '"vendor_name":"Demo","line_items":[],"subtotal_minor":300,"tax_minor":30,'
        '"total_minor":999,"status":"invalid","warnings":["ARITHMETIC_MISMATCH"]}'
    )
    res = validate_extraction_text(payload)
    assert res.is_acceptable is True
    assert res.parsed is not None
    assert res.parsed.status == InvoiceStatus.INVALID
