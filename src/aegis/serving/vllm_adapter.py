"""OpenAI-compatible vLLM HTTP model adapter."""

from __future__ import annotations

import time
from typing import Any

import httpx

from aegis.models.base import ModelAdapter, ModelRequest, ModelResponse, TokenUsage
from aegis.models.prompts import SYSTEM_PROMPT, build_zero_shot_prompt


class VLLMAdapter(ModelAdapter):
    """HTTP adapter for vLLM OpenAI-compatible `/v1/chat/completions` endpoint."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8001/v1",
        model_id: str = "Qwen/Qwen2.5-1.5B-Instruct",
        model_revision: str = "vllm-main",
        timeout_seconds: float = 15.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._model_id = model_id
        self._model_revision = model_revision
        self._timeout_seconds = timeout_seconds

    @property
    def model_id(self) -> str:
        return self._model_id

    @property
    def model_revision(self) -> str:
        return self._model_revision

    def health(self) -> dict[str, Any]:
        try:
            with httpx.Client(timeout=2.0) as client:
                resp = client.get(f"{self._base_url}/models")
                if resp.status_code == 200:
                    return {
                        "model_id": self._model_id,
                        "model_revision": self._model_revision,
                        "status": "ready",
                        "is_mock": False,
                    }
        except httpx.HTTPError:
            pass
        return {
            "model_id": self._model_id,
            "model_revision": self._model_revision,
            "status": "unavailable",
            "is_mock": False,
        }

    def generate(self, request: ModelRequest) -> ModelResponse:
        start = time.perf_counter()
        payload = {
            "model": self._model_id,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_zero_shot_prompt(request.text)},
            ],
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
            "seed": request.seed,
        }
        with httpx.Client(timeout=self._timeout_seconds) as client:
            resp = client.post(f"{self._base_url}/chat/completions", json=payload)
            resp.raise_for_status()
            data = resp.json()

        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        return ModelResponse(
            text=content,
            usage=TokenUsage(
                input_tokens=int(usage.get("prompt_tokens", 0)),
                output_tokens=int(usage.get("completion_tokens", 0)),
            ),
            latency_ms=elapsed_ms,
            model_id=self._model_id,
            model_revision=self._model_revision,
            is_mock=False,
        )
