"""Hugging Face Transformers model adapter (CPU, GPU, and quantized backends)."""

from __future__ import annotations

import time
from typing import Any

from aegis.models.base import (
    InferenceProvenance,
    ModelAdapter,
    ModelRequest,
    ModelResponse,
    TokenUsage,
)
from aegis.models.prompts import SYSTEM_PROMPT, build_extraction_prompt


class TransformersAdapter(ModelAdapter):
    """Transformers-backed ModelAdapter supporting CPU, CUDA GPU, and 4-bit/8-bit modes."""

    def __init__(
        self,
        model_id: str = "Qwen/Qwen2.5-0.5B-Instruct",
        model_revision: str = "main",
        few_shot: bool = False,
        device_map: str = "auto",
        quantization_mode: str = "none",
    ) -> None:
        self.model_id = model_id
        self.model_revision = model_revision
        self.few_shot = few_shot
        self.device_map = device_map
        self.quantization_mode = quantization_mode
        self._model: Any = None
        self._tokenizer: Any = None
        self._resolved_device: str = "cpu"
        self._backend_name: str = "transformers_cpu"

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
        if self._tokenizer.pad_token is None:
            self._tokenizer.pad_token = self._tokenizer.eos_token

        has_cuda = torch.cuda.is_available()
        model_kwargs: dict[str, Any] = {"revision": self.model_revision}
        if has_cuda and self.quantization_mode in {"4bit_nf4", "8bit"}:
            from transformers import BitsAndBytesConfig

            if self.quantization_mode == "4bit_nf4":
                model_kwargs["quantization_config"] = BitsAndBytesConfig(
                    load_in_4bit=True,
                    bnb_4bit_quant_type="nf4",
                    bnb_4bit_use_double_quant=True,
                    bnb_4bit_compute_dtype=(
                        torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
                    ),
                )
            else:
                model_kwargs["quantization_config"] = BitsAndBytesConfig(load_in_8bit=True)
            model_kwargs["device_map"] = self.device_map
            self._backend_name = "transformers_quantized"
            self._resolved_device = "cuda:0"
        elif has_cuda:
            model_kwargs["torch_dtype"] = (
                torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
            )
            model_kwargs["device_map"] = self.device_map
            self._backend_name = "transformers_gpu"
            self._resolved_device = "cuda:0"
        else:
            if self.quantization_mode != "none":
                raise RuntimeError(
                    f"Quantization mode '{self.quantization_mode}' requires CUDA GPU."
                )
            model_kwargs["torch_dtype"] = torch.float32
            self._backend_name = "transformers_cpu"
            self._resolved_device = "cpu"

        self._model = AutoModelForCausalLM.from_pretrained(self.model_id, **model_kwargs)
        self._model.eval()

    def _format_prompt(self, raw_text: str) -> str:
        user_msg = build_extraction_prompt(raw_text, few_shot=self.few_shot)
        if hasattr(self._tokenizer, "apply_chat_template"):
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_msg},
            ]
            return str(
                self._tokenizer.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True
                )
            )
        return f"{SYSTEM_PROMPT}\n\n{user_msg}"

    def generate(self, request: ModelRequest) -> ModelResponse:
        return self.generate_batch([request])[0]

    def generate_batch(self, requests: list[ModelRequest]) -> list[ModelResponse]:
        self._lazy_load()
        import torch

        if not requests:
            return []

        prompts = [self._format_prompt(req.text) for req in requests]
        self._tokenizer.padding_side = "left"
        start = time.perf_counter()
        inputs = self._tokenizer(prompts, return_tensors="pt", padding=True)
        if torch.cuda.is_available():
            inputs = {k: v.to(self._model.device) for k, v in inputs.items()}

        max_new = max(r.max_tokens for r in requests)
        temp = requests[0].temperature
        with torch.no_grad():
            outputs = self._model.generate(
                **inputs,
                max_new_tokens=max_new,
                do_sample=temp > 0.0,
                temperature=temp if temp > 0.0 else None,
                pad_token_id=self._tokenizer.pad_token_id,
            )
        total_ms = max(0.1, (time.perf_counter() - start) * 1000.0)
        per_req_ms = round(total_ms / len(requests), 3)
        prompt_seq_len = int(inputs["input_ids"].shape[1])

        responses: list[ModelResponse] = []
        for idx, req in enumerate(requests):
            gen_ids = outputs[idx][prompt_seq_len:]
            text = self._tokenizer.decode(gen_ids, skip_special_tokens=True).strip()
            in_toks = int(inputs["attention_mask"][idx].sum().item())
            out_toks = int((gen_ids != self._tokenizer.pad_token_id).sum().item())
            responses.append(
                ModelResponse(
                    text=text,
                    usage=TokenUsage(input_tokens=in_toks, output_tokens=out_toks),
                    latency_ms=per_req_ms,
                    model_revision=self.model_revision,
                    is_mock=False,
                    provenance=InferenceProvenance(
                        model_id=self.model_id,
                        model_revision=self.model_revision,
                        backend=self._backend_name,
                        device=self._resolved_device,
                        quantization_mode=self.quantization_mode,
                        execution_mode="real",
                        generation_params={
                            "temperature": req.temperature,
                            "max_tokens": req.max_tokens,
                            "seed": req.seed,
                        },
                    ),
                    raw_metadata={"adapter": "TransformersAdapter"},
                )
            )
        return responses
