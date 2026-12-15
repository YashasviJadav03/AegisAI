"""Pydantic domain schemas and data contracts for invoice extraction."""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

SUPPORTED_CURRENCIES: frozenset[str] = frozenset({"USD", "EUR", "GBP", "CAD", "AUD", "INR"})


class InvoiceStatus(str, Enum):
    """Controlled status values for extracted invoices."""

    OK = "ok"
    INSUFFICIENT_INFORMATION = "insufficient_information"
    INVALID = "invalid"


class WarningCode(str, Enum):
    """Controlled warning codes emitted during extraction and validation."""

    MISSING_INVOICE_NUMBER = "MISSING_INVOICE_NUMBER"
    MISSING_ISSUE_DATE = "MISSING_ISSUE_DATE"
    MISSING_VENDOR_NAME = "MISSING_VENDOR_NAME"
    MISSING_CURRENCY = "MISSING_CURRENCY"
    UNSUPPORTED_CURRENCY = "UNSUPPORTED_CURRENCY"
    MULTIPLE_CURRENCIES = "MULTIPLE_CURRENCIES"
    DUPLICATE_FIELD = "DUPLICATE_FIELD"
    UNSUPPORTED_DISCOUNT = "UNSUPPORTED_DISCOUNT"
    MALFORMED_AMOUNT = "MALFORMED_AMOUNT"
    ARITHMETIC_MISMATCH = "ARITHMETIC_MISMATCH"
    ADVERSARIAL_INPUT = "ADVERSARIAL_INPUT"
    LOW_CONFIDENCE = "LOW_CONFIDENCE"
    SCHEMA_VALIDATION_FAILED = "SCHEMA_VALIDATION_FAILED"


class LineItem(BaseModel):
    """Single invoice line item with integer minor-unit monetary values."""

    model_config = ConfigDict(extra="forbid")

    description: str = Field(..., min_length=1)
    quantity: int | float = Field(..., gt=0)
    unit_price_minor: int = Field(..., ge=0)
    amount_minor: int = Field(..., ge=0)


class InvoiceExtraction(BaseModel):
    """Strict output schema for structured invoice extraction."""

    model_config = ConfigDict(extra="forbid")

    invoice_number: str | None = None
    issue_date: date | None = None
    currency: str | None = None
    vendor_name: str | None = None
    line_items: list[LineItem] = Field(default_factory=list)
    subtotal_minor: int | None = Field(default=None, ge=0)
    tax_minor: int | None = Field(default=None, ge=0)
    total_minor: int | None = Field(default=None, ge=0)
    status: InvoiceStatus = InvoiceStatus.OK
    warnings: list[WarningCode] = Field(default_factory=list)

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().upper()
        if normalized not in SUPPORTED_CURRENCIES:
            raise ValueError(
                f"Unsupported currency '{value}'. Supported two-decimal currencies: "
                f"{sorted(SUPPORTED_CURRENCIES)}"
            )
        return normalized


class DatasetRecord(BaseModel):
    """Input JSONL record contract for synthetic and challenge datasets."""

    model_config = ConfigDict(extra="forbid")

    example_id: str = Field(..., min_length=1)
    template_group: str = Field(..., min_length=1)
    source: str = Field(..., min_length=1)
    license: str = Field(..., min_length=1)
    raw_text: str = Field(..., min_length=1)
    difficulty: Literal["easy", "medium", "hard", "challenge"]
    expected_output: InvoiceExtraction
    generator_version: str = Field(..., min_length=1)
    seed: int
