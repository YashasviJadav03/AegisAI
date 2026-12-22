"""PEFT LoRA adapter inference backend."""

from __future__ import annotations

from pathlib import Path

from aegis.models.base import ModelRequest, ModelResponse
from aegis.models.transformers_adapter import TransformersAdapter


class PeftAdapter(TransformersAdapter):
    """Loads a saved PEFT LoRA adapter onto a pinned base Transformers model."""

    def __init__(
        self,
        adapter_path: str | Path,
        base_model_id: str = "Qwen/Qwen2.5-0.5B-Instruct",
        base_model_revision: str = "main",
        quantization_mode: str = "none",
    ) -> None:
        super().__init__(
            model_id=base_model_id,
            model_revision=base_model_revision,
            quantization_mode=quantization_mode,
        )
        self.adapter_path = str(adapter_path)

    def _lazy_load(self) -> None:
        if self._model is not None and self._tokenizer is not None:
            return
        super()._lazy_load()
        try:
            from peft import PeftModel
        except ImportError as exc:
            raise RuntimeError(
                "PeftAdapter requires `peft`. Install with `pip install -e '.[gpu]'`."
            ) from exc

        self._model = PeftModel.from_pretrained(self._model, self.adapter_path)
        self._model.eval()
        self._backend_name = "peft_adapter"

    def generate_batch(self, requests: list[ModelRequest]) -> list[ModelResponse]:
        responses = super().generate_batch(requests)
        for resp in responses:
            if resp.provenance is not None:
                resp.provenance.adapter_id = self.adapter_path
                resp.provenance.backend = "peft_adapter"
        return responses
