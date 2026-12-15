"""FastAPI application entrypoint for AegisAI (Phase 0 contract + mock extraction)."""

from __future__ import annotations

import uuid

from fastapi import FastAPI

from aegis import __version__
from aegis.api.schemas import (
    AttemptTrace,
    ExtractRequest,
    ExtractResponse,
    HealthResponse,
    ReadyResponse,
)
from aegis.config import AppSettings
from aegis.data.schemas import InvoiceExtraction
from aegis.models.base import ModelRequest
from aegis.models.mock import MockModelAdapter


def create_app(settings: AppSettings | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    cfg = settings or AppSettings()
    mock_adapter = MockModelAdapter()

    application = FastAPI(
        title="AegisAI",
        version=__version__,
        description="Adaptive LLM training, routing, and inference optimization platform",
    )

    @application.get("/healthz", response_model=HealthResponse)
    def healthz() -> HealthResponse:
        return HealthResponse(status="ok", mock_mode=cfg.mock_mode)

    @application.get("/readyz", response_model=ReadyResponse)
    def readyz() -> ReadyResponse:
        health = mock_adapter.health()
        return ReadyResponse(
            status="ready",
            models={health["model_id"]: health["status"]},
        )

    @application.post("/v1/extract", response_model=ExtractResponse)
    def extract_invoice(payload: ExtractRequest) -> ExtractResponse:
        req_id = payload.request_id or f"req_{uuid.uuid4().hex[:12]}"
        model_resp = mock_adapter.generate(ModelRequest(text=payload.text))
        parsed = InvoiceExtraction.model_validate_json(model_resp.text)

        attempt = AttemptTrace(
            model_id=mock_adapter.model_id,
            model_revision=model_resp.model_revision,
            latency_ms=model_resp.latency_ms,
            input_tokens=model_resp.usage.input_tokens,
            output_tokens=model_resp.usage.output_tokens,
            cost_usd=0.0,
            validation_status="valid",
            error_code=None,
        )

        return ExtractResponse(
            request_id=req_id,
            status=parsed.status.value,
            output=parsed,
            model=mock_adapter.model_id,
            route_reason="phase0_mock_default",
            attempts=[attempt],
            latency_ms=model_resp.latency_ms,
            usage={
                "input_tokens": model_resp.usage.input_tokens,
                "output_tokens": model_resp.usage.output_tokens,
                "total_tokens": model_resp.usage.total_tokens,
            },
            cost_estimate=0.0,
            is_mock=model_resp.is_mock,
        )

    return application


app = create_app()
