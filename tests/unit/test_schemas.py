"""Unit tests for Phase 0 domain schemas and config loader."""

from datetime import date

import pytest
from pydantic import ValidationError

from aegis.config import AppSettings, load_yaml_config
from aegis.data.schemas import (
    DatasetRecord,
    InvoiceExtraction,
    InvoiceStatus,
    LineItem,
    WarningCode,
)


def test_invoice_extraction_valid_example() -> None:
    record = InvoiceExtraction(
        invoice_number="INV-101",
        issue_date=date(2026, 1, 15),
        currency="usd",
        vendor_name="Demo Supplies",
        line_items=[
            LineItem(
                description="pens",
                quantity=2,
                unit_price_minor=150,
                amount_minor=300,
            )
        ],
        subtotal_minor=300,
        tax_minor=30,
        total_minor=330,
        status=InvoiceStatus.OK,
        warnings=[],
    )
    assert record.currency == "USD"
    assert record.total_minor == 330


def test_invoice_extraction_rejects_extra_fields() -> None:
    with pytest.raises(ValidationError):
        InvoiceExtraction(
            invoice_number="INV-102",
            unexpected_field="nope",  # type: ignore[call-arg]
        )


def test_invoice_extraction_rejects_unsupported_currency() -> None:
    with pytest.raises(ValidationError):
        InvoiceExtraction(currency="JPY")


def test_dataset_record_contract() -> None:
    rec = DatasetRecord(
        example_id="ex_001",
        template_group="tmpl_a",
        source="synthetic",
        license="Apache-2.0",
        raw_text="Invoice INV-101, total 3.30 USD",
        difficulty="easy",
        expected_output=InvoiceExtraction(
            invoice_number="INV-101",
            currency="USD",
            total_minor=330,
            warnings=[WarningCode.MISSING_ISSUE_DATE, WarningCode.MISSING_VENDOR_NAME],
        ),
        generator_version="1.0.0",
        seed=42,
    )
    assert rec.example_id == "ex_001"


def test_config_loaders() -> None:
    data_cfg = load_yaml_config("configs/data/default.yaml")
    assert data_cfg["seed"] == 42
    settings = AppSettings()
    assert settings.mock_mode is True
