"""Unit tests for the deterministic MockModelAdapter."""

from aegis.data.schemas import InvoiceExtraction, InvoiceStatus
from aegis.models.base import ModelRequest
from aegis.models.mock import MockModelAdapter


def test_mock_adapter_parses_spec_example() -> None:
    adapter = MockModelAdapter()
    req = ModelRequest(
        text=(
            "Invoice INV-101, dated 2026-01-15, Vendor Demo Supplies, USD, "
            "2 pens at 1.50 each, subtotal 3.00, tax 0.30, total 3.30"
        )
    )
    resp = adapter.generate(req)
    assert resp.is_mock is True
    assert resp.model_revision == "mock-rev-0001"
    assert resp.usage.input_tokens > 0
    assert resp.usage.output_tokens > 0

    parsed = InvoiceExtraction.model_validate_json(resp.text)
    assert parsed.invoice_number == "INV-101"
    assert str(parsed.issue_date) == "2026-01-15"
    assert parsed.vendor_name == "Demo Supplies"
    assert parsed.currency == "USD"
    assert len(parsed.line_items) == 1
    assert parsed.line_items[0].quantity == 2
    assert parsed.line_items[0].unit_price_minor == 150
    assert parsed.line_items[0].amount_minor == 300
    assert parsed.subtotal_minor == 300
    assert parsed.tax_minor == 30
    assert parsed.total_minor == 330
    assert parsed.status == InvoiceStatus.OK
