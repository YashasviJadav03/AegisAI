"""Hugging Face Transformers model adapter (CPU smoke / GPU) and mock teacher."""

from __future__ import annotations

import time
from typing import Any

from aegis.models.base import ModelAdapter, ModelRequest, ModelResponse, TokenUsage
from aegis.models.prompts import build_extraction_prompt


class TransformersAdapter(ModelAdapter):
    """Transformers-backed ModelAdapter supporting local CPU smoke tests and GPU inference."""

    def __init__(
        self,
        model_id: str = "Qwen/Qwen2.5-0.5B-Instruct",
        model_revision: str = "main",
        few_shot: bool = False,
        device_map: str = "auto",
    ) -> None:
        self.model_id = model_id
        self.model_revision = model_revision
        self.few_shot = few_shot
        self.device_map = device_map
        self._model: Any = None
        self._tokenizer: Any = None

    def _lazy_load(self) -> None:
        if self._model is not None and self._tokenizer is not None:
            return
        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer
        except ImportError as exc:
            raise RuntimeError(
                "TransformersAdapter requires optional dependencies. "
                "Install with `pip install -e '.[cpu-llm]'` or `pip install -e '.[gpu]'`."
            ) from exc

        self._tokenizer = AutoTokenizer.from_pretrained(
            self.model_id,
            revision=self.model_revision,
        )
        dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32
        self._model = AutoModelForCausalLM.from_pretrained(
            self.model_id,
            revision=self.model_revision,
            torch_dtype=dtype,
            device_map=self.device_map if torch.cuda.is_available() else None,
        )

    def generate(self, request: ModelRequest) -> ModelResponse:
        self._lazy_load()
        import torch

        prompt = build_extraction_prompt(request.text, few_shot=self.few_shot)
        start = time.perf_counter()
        inputs = self._tokenizer(prompt, return_tensors="pt")
        if torch.cuda.is_available():
            inputs = {k: v.to(self._model.device) for k, v in inputs.items()}

        input_len = int(inputs["input_ids"].shape[1])
        with torch.no_grad():
            outputs = self._model.generate(
                **inputs,
                max_new_tokens=request.max_tokens,
                do_sample=request.temperature > 0.0,
                temperature=request.temperature if request.temperature > 0.0 else None,
            )
        generated_ids = outputs[0][input_len:]
        text = self._tokenizer.decode(generated_ids, skip_special_tokens=True)
        latency_ms = max(0.1, (time.perf_counter() - start) * 1000.0)
        return ModelResponse(
            text=text.strip(),
            usage=TokenUsage(
                input_tokens=input_len,
                output_tokens=int(len(generated_ids)),
            ),
            latency_ms=round(latency_ms, 3),
            model_revision=self.model_revision,
            is_mock=False,
            raw_metadata={"adapter": "TransformersAdapter"},
        )
