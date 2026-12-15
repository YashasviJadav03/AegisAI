"""API request and response contracts."""

from __future__ import annotations

from pydantic import BaseModel, Field

from aegis.data.schemas import InvoiceExtraction


class RoutingPolicy(BaseModel):
    """Per-request quality, latency, and cost constraints."""

    quality_threshold: float = Field(default=0.85, ge=0.0, le=1.0)
    max_latency_ms: int = Field(default=5000, ge=50, le=120000)
    max_cost_usd: float = Field(default=0.05, ge=0.0)


class ExtractRequest(BaseModel):
    """POST /v1/extract payload."""

    text: str = Field(..., min_length=1, max_length=12000)
    policy: RoutingPolicy = Field(default_factory=RoutingPolicy)
    request_id: str | None = None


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


class HealthResponse(BaseModel):
    """GET /healthz response."""

    status: str
    service: str = "aegisai"
    mock_mode: bool


class ReadyResponse(BaseModel):
    """GET /readyz response."""

    status: str
    models: dict[str, str]
