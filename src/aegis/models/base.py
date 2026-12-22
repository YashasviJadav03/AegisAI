"""Base model adapter contract: generate(request) -> text, usage, latency, provenance."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Literal

from pydantic import BaseModel, Field


class TokenUsage(BaseModel):
    """Token counts reported by a model backend."""

    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


class InferenceProvenance(BaseModel):
    """Explicit backend and execution provenance for every model response."""

    model_id: str
    model_revision: str
    adapter_id: str | None = None
    backend: str
    device: str = "cpu"
    quantization_mode: str = "none"
    execution_mode: Literal["real", "simulated"]
    generation_params: dict[str, Any] = Field(default_factory=dict)


class ModelRequest(BaseModel):
    """Normalized inference request passed to any ModelAdapter."""

    text: str = Field(..., min_length=1)
    prompt_version: str = "v1"
    max_tokens: int = Field(default=512, ge=1, le=4096)
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    seed: int = 42
    metadata: dict[str, Any] = Field(default_factory=dict)


class ModelResponse(BaseModel):
    """Normalized inference response returned by any ModelAdapter."""

    text: str
    usage: TokenUsage
    latency_ms: float = Field(..., ge=0.0)
    model_revision: str
    is_mock: bool = False
    provenance: InferenceProvenance | None = None
    raw_metadata: dict[str, Any] = Field(default_factory=dict)


class ModelAdapter(ABC):
    """Abstract interface for mock, Transformers, PEFT, vLLM HTTP, and teacher adapters."""

    model_id: str
    model_revision: str

    @abstractmethod
    def generate(self, request: ModelRequest) -> ModelResponse:
        """Generate structured extraction text for a given request."""

    def generate_batch(self, requests: list[ModelRequest]) -> list[ModelResponse]:
        """Generate responses for a batch of requests (sequential default)."""
        return [self.generate(req) for req in requests]

    def health(self) -> dict[str, Any]:
        """Return adapter readiness and revision metadata."""
        return {
            "model_id": self.model_id,
            "model_revision": self.model_revision,
            "status": "ready",
        }
