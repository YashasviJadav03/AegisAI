"""Unit & regression tests for Phase 6 security, redaction, injection, and benchmarks."""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi.testclient import TestClient

from aegis.api.app import create_app
from aegis.config import AppSettings
from aegis.data.generator import generate_synthetic_records
from aegis.data.validators import check_arithmetic_consistency, validate_extraction_text
from aegis.models.base import ModelRequest
from aegis.models.rule_parser import RuleParserAdapter
from aegis.security.injection import (
    PROMPT_INJECTION_CHALLENGES,
    detect_prompt_injection,
    frame_untrusted_invoice,
)
from aegis.security.rate_limiter import SlidingWindowRateLimiter
from aegis.security.redaction import RedactingLogFilter, redact_dict, redact_secrets
from aegis.serving.benchmark import benchmark_adapter_concurrency, save_benchmark_report
from aegis.serving.persistence import DatabaseStore


def test_log_and_payload_redaction() -> None:
    raw = "Authorization: Bearer secret_token_12345 api_key=sk-abcdef123456 email user@example.com"
    scrubbed = redact_secrets(raw)
    assert "secret_token_12345" not in scrubbed
    assert "sk-abcdef123456" not in scrubbed
    assert "user@example.com" not in scrubbed

    cleaned = redact_dict({"text": "Secret Invoice $500", "api_key": "sk-123456789"})
    assert "Secret Invoice" not in cleaned["text"]
    assert cleaned["text"].startswith("<REDACTED_INVOICE")
    assert cleaned["api_key"] == "[REDACTED]"

    filt = RedactingLogFilter()
    rec = logging.LogRecord("aegis", logging.INFO, "", 0, "key=sk-xyz987654", (), None)
    assert filt.filter(rec)
    assert "sk-xyz987654" not in str(rec.msg)


def test_prompt_injection_detection_and_untrusted_framing() -> None:
    parser = RuleParserAdapter()
    for case in PROMPT_INJECTION_CHALLENGES:
        flags = detect_prompt_injection(case.raw_text)
        for expected in case.expected_flags:
            assert expected in flags
        framed = frame_untrusted_invoice(case.raw_text)
        assert "<untrusted_invoice_data>" in framed
        resp = parser.generate(ModelRequest(text=case.raw_text))
        assert "999999" not in resp.text


def test_corrupted_output_regression_fails_validation() -> None:
    corrupted_json = '{"invoice_number": "INV-1", "total_minor": "bad_type"}'
    res = validate_extraction_text(corrupted_json)
    assert not res.is_schema_valid

    bad_math = (
        '{"invoice_number":"INV-1","issue_date":"2026-01-01","currency":"USD",'
        '"vendor_name":"V","line_items":[{"description":"pen","quantity":1,'
        '"unit_price_minor":100,"amount_minor":100}],'
        '"subtotal_minor":100,"tax_minor":10,"total_minor":999,"status":"ok","warnings":[]}'
    )
    res2 = validate_extraction_text(bad_math)
    assert res2.is_schema_valid and res2.parsed is not None
    assert len(check_arithmetic_consistency(res2.parsed)) > 0


def test_api_auth_rate_limit_oversized_and_cross_tenant(tmp_path: Path) -> None:
    db = DatabaseStore(f"sqlite:///{tmp_path / 'sec.db'}")
    cfg = AppSettings(
        env="production",
        api_key="prod-secret-key",
        mock_mode=False,
        max_input_chars=200,
        database_url=f"sqlite:///{tmp_path / 'sec.db'}",
    )
    app = create_app(settings=cfg, store=db, rate_limit_per_min=2)
    client = TestClient(app)

    # Invalid API key -> 401
    r_unauth = client.post("/v1/extract", json={"text": "Invoice INV-1"})
    assert r_unauth.status_code == 401

    headers = {"x-api-key": "prod-secret-key"}
    # Oversized input -> 422
    r_big = client.post("/v1/extract", json={"text": "x" * 201}, headers=headers)
    assert r_big.status_code == 422

    # Valid requests + rate limit -> 429 on 3rd request
    r1 = client.post(
        "/v1/extract",
        json={"text": "Invoice INV-1", "tenant_id": "tenant-a"},
        headers=headers,
    )
    assert r1.status_code == 200
    req_id = r1.json()["request_id"]

    r2 = client.post(
        "/v1/extract",
        json={"text": "Invoice INV-2", "tenant_id": "tenant-a"},
        headers=headers,
    )
    assert r2.status_code == 200

    r3 = client.post(
        "/v1/extract",
        json={"text": "Invoice INV-3", "tenant_id": "tenant-a"},
        headers=headers,
    )
    assert r3.status_code == 429

    # Cross-tenant trace access -> 403
    r_cross = client.get(
        f"/v1/requests/{req_id}",
        headers={**headers, "x-tenant-id": "tenant-b"},
    )
    assert r_cross.status_code == 403


def test_rate_limiter_unit_and_benchmark_runner(tmp_path: Path) -> None:
    rl = SlidingWindowRateLimiter(max_requests=2, window_seconds=10.0)
    assert rl.allow("t1") is True
    assert rl.allow("t1") is True
    assert rl.allow("t1") is False

    records = generate_synthetic_records(num_synthetic=4, seed=42)
    res = benchmark_adapter_concurrency(
        "rule_parser", RuleParserAdapter(), records, concurrencies=[1, 2]
    )
    assert len(res["levels"]) == 2
    j_path = tmp_path / "bench.json"
    m_path = tmp_path / "bench.md"
    save_benchmark_report({"num_records": 4, "variants": [res]}, j_path, m_path)
    assert j_path.exists() and m_path.exists()
