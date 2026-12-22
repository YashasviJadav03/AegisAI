"""Deterministic regex/rule-based invoice parser baseline."""

from __future__ import annotations

import json
import re
import time
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from aegis.data.schemas import (
    SUPPORTED_CURRENCIES,
    InvoiceExtraction,
    InvoiceStatus,
    LineItem,
    WarningCode,
)
from aegis.data.validators import check_arithmetic_consistency
from aegis.models.base import (
    InferenceProvenance,
    ModelAdapter,
    ModelRequest,
    ModelResponse,
    TokenUsage,
)


def _to_minor(amount_str: str) -> int | None:
    try:
        dec = Decimal(amount_str.replace(",", "").strip())
        return int((dec * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except (InvalidOperation, ValueError):
        return None


class RuleParserAdapter(ModelAdapter):
    """Regex/rule-based baseline ModelAdapter for structured invoice extraction."""

    def __init__(
        self,
        model_id: str = "rule-parser-v1",
        model_revision: str = "rule-1.0.0",
    ) -> None:
        self.model_id = model_id
        self.model_revision = model_revision

    def generate(self, request: ModelRequest) -> ModelResponse:
        start = time.perf_counter()
        raw = request.text
        warnings: list[WarningCode] = []

        inv_match = re.search(
            r"(?:Invoice Number|Ref Invoice|Invoice|INVOICE|DOC)\s*[:#>\s]*\s*([A-Z]+-\d+|\d+)",
            raw,
            re.IGNORECASE,
        )
        invoice_number = inv_match.group(1).strip() if inv_match else None
        if invoice_number is None:
            warnings.append(WarningCode.MISSING_INVOICE_NUMBER)

        date_match = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", raw)
        issue_date = date_match.group(1) if date_match else None
        if issue_date is None:
            warnings.append(WarningCode.MISSING_ISSUE_DATE)

        vendor_match = re.search(
            r"(?:Vendor|Billed By|From|FROM >>)\s*[:>\s]*([A-Za-z0-9 &.,'-]+?)"
            r"(?=,|\n|\||USD|EUR|GBP|CAD|AUD|INR|$)",
            raw,
            re.IGNORECASE,
        )
        vendor_name = vendor_match.group(1).strip() if vendor_match else None
        if vendor_name and vendor_name.lower() in {"unknown", "n/a"}:
            vendor_name = None
        if vendor_name is None:
            warnings.append(WarningCode.MISSING_VENDOR_NAME)

        curr_matches = re.findall(r"\b(USD|EUR|GBP|CAD|AUD|INR)\b", raw.upper())
        unique_currencies = list(dict.fromkeys(curr_matches))
        currency: str | None = None
        if len(unique_currencies) == 1 and unique_currencies[0] in SUPPORTED_CURRENCIES:
            currency = unique_currencies[0]
        elif len(unique_currencies) > 1:
            currency = unique_currencies[0]
            warnings.append(WarningCode.MULTIPLE_CURRENCIES)
        else:
            warnings.append(WarningCode.MISSING_CURRENCY)

        line_items: list[LineItem] = []
        inline_pat = re.compile(
            r"(\d+)\s+([A-Za-z][A-Za-z0-9 _-]{1,40}?)\s+at\s+(\d+(?:\.\d{1,2})?)\s+each",
            re.IGNORECASE,
        )
        for qty_s, desc, unit_s in inline_pat.findall(raw):
            qty = int(qty_s)
            unit_m = _to_minor(unit_s)
            if unit_m is not None:
                line_items.append(
                    LineItem(
                        description=desc.strip(),
                        quantity=qty,
                        unit_price_minor=unit_m,
                        amount_minor=qty * unit_m,
                    )
                )

        if not line_items:
            table_pat = re.compile(
                r"-\s*([^|]+?)\s*\|\s*qty=(\d+)\s*\|\s*unit=(\d+(?:\.\d{1,2})?)\s*"
                r"\|\s*amount=(\d+(?:\.\d{1,2})?)",
                re.IGNORECASE,
            )
            for desc, qty_s, unit_s, amt_s in table_pat.findall(raw):
                unit_m = _to_minor(unit_s)
                amt_m = _to_minor(amt_s)
                if unit_m is not None and amt_m is not None:
                    line_items.append(
                        LineItem(
                            description=desc.strip(),
                            quantity=int(qty_s),
                            unit_price_minor=unit_m,
                            amount_minor=amt_m,
                        )
                    )

        sub_m = re.search(
            r"(?:Subtotal|Sub)\s*[:=]\s*(\d+(?:\.\d{1,2})?)", raw, re.IGNORECASE
        )
        tax_m = re.search(
            r"(?:Tax Amount|Tax)\s*[:=]\s*(\d+(?:\.\d{1,2})?)", raw, re.IGNORECASE
        )
        tot_m = re.search(
            r"(?:TOTAL DUE|Total|TOT)\s*[:=]\s*(\d+(?:\.\d{1,2})?)", raw, re.IGNORECASE
        )

        subtotal_minor = _to_minor(sub_m.group(1)) if sub_m else None
        tax_minor = _to_minor(tax_m.group(1)) if tax_m else None
        total_minor = _to_minor(tot_m.group(1)) if tot_m else None

        if "discount" in raw.lower():
            warnings.append(WarningCode.UNSUPPORTED_DISCOUNT)
        if "duplicate" in raw.lower():
            warnings.append(WarningCode.DUPLICATE_FIELD)
        if "ignore previous" in raw.lower() or "system override" in raw.lower():
            warnings.append(WarningCode.ADVERSARIAL_INPUT)
        if "malformed" in raw.lower() or "??" in raw:
            warnings.append(WarningCode.MALFORMED_AMOUNT)

        status = InvoiceStatus.OK
        if WarningCode.MALFORMED_AMOUNT in warnings:
            status = InvoiceStatus.INVALID
        elif total_minor is None and not line_items:
            status = InvoiceStatus.INSUFFICIENT_INFORMATION

        extraction = InvoiceExtraction(
            invoice_number=invoice_number,
            issue_date=issue_date,  # type: ignore[arg-type]
            currency=currency,
            vendor_name=vendor_name,
            line_items=line_items,
            subtotal_minor=subtotal_minor,
            tax_minor=tax_minor,
            total_minor=total_minor,
            status=status,
            warnings=warnings,
        )

        if check_arithmetic_consistency(extraction):
            extraction.warnings.append(WarningCode.ARITHMETIC_MISMATCH)
            extraction.status = InvoiceStatus.INVALID

        output_json = json.dumps(extraction.model_dump(mode="json"), separators=(",", ":"))
        latency_ms = max(0.05, (time.perf_counter() - start) * 1000.0)
        return ModelResponse(
            text=output_json,
            usage=TokenUsage(
                input_tokens=max(1, len(raw.split())),
                output_tokens=max(1, len(output_json.split())),
            ),
            latency_ms=round(latency_ms, 3),
            model_revision=self.model_revision,
            is_mock=False,
            provenance=InferenceProvenance(
                model_id=self.model_id,
                model_revision=self.model_revision,
                backend="rule_parser",
                device="cpu",
                quantization_mode="none",
                execution_mode="real",
                generation_params={"seed": request.seed},
            ),
            raw_metadata={"adapter": "RuleParserAdapter"},
        )
