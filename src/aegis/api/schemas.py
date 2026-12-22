"""API request and response contracts."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from aegis.data.schemas import InvoiceExtraction


class RoutingPolicy(BaseModel):
    """Per-request quality, latency, and cost constraints."""

    quality_threshold: float = Field(default=0.85, ge=0.0, le=1.0)
    max_latency_ms: int = Field(default=5000, ge=50, le=120000)
    max_cost_usd: float = Field(default=0.05, ge=0.0)
    policy_mode: str = Field(
        default="balanced", pattern="^(quality_first|latency_first|cost_first|balanced)$"
    )


class ExtractRequest(BaseModel):
    """POST /v1/extract payload."""

    text: str = Field(..., min_length=1, max_length=12000)
    policy: RoutingPolicy = Field(default_factory=RoutingPolicy)
    request_id: str | None = None
    tenant_id: str = Field(default="default", min_length=1, max_length=64)


class AttemptTrace(BaseModel):
    """Execution trace for a single model attempt."""

    model_id: str
    model_revision: str
    latency_ms: float
    input_tokens: int
    output_tokens: int
    cost_usd: float
    validation_status: str
    error_code: str | None = None


class ExtractResponse(BaseModel):
    """POST /v1/extract response contract."""

    request_id: str
    status: str
    output: InvoiceExtraction | None = None
    model: str
    route_reason: str
    attempts: list[AttemptTrace]
    latency_ms: float
    usage: dict[str, int]
    cost_estimate: float
    is_mock: bool = True
    cache_hit: bool = False
    execution_mode: str = "simulated"
    backend: str = "mock"
    adapter_id: str | None = None
    routing_details: dict[str, Any] | None = None


class ArenaCompareRequest(BaseModel):
    """POST /v1/arena/compare payload."""

    text: str = Field(..., min_length=1, max_length=12000)


class FeedbackRequest(BaseModel):
    """POST /v1/feedback payload."""

    request_id: str
    corrected_output: dict[str, Any]
    rating: int = Field(..., ge=1, le=5)


class FeedbackResponse(BaseModel):
    """POST /v1/feedback response."""

    feedback_id: str
    request_id: str
    status: str = "accepted"
    quarantined: bool = True


class HealthResponse(BaseModel):
    """GET /healthz response."""

    status: str
    service: str = "aegisai"
    mock_mode: bool


class ReadyResponse(BaseModel):
    """GET /readyz response."""

    status: str
    models: dict[str, str]
