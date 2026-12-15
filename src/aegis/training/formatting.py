"""Chat formatting, assistant-only token masking, and truncation verification."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Protocol

from aegis.data.schemas import DatasetRecord
from aegis.models.prompts import SYSTEM_PROMPT

IGNORE_INDEX = -100


class TokenizerLike(Protocol):
    """Minimal tokenizer protocol for CPU/GPU formatting and masking tests."""

    def encode(self, text: str, add_special_tokens: bool = False) -> list[int]: ...
    def decode(self, ids: list[int], skip_special_tokens: bool = True) -> str: ...


@dataclass
class FormattedSample:
    """Tokenized SFT sample with prompt tokens masked to -100."""

    example_id: str
    prompt_text: str
    target_text: str
    input_ids: list[int]
    labels: list[int]
    attention_mask: list[int]


def format_chat_messages(record: DatasetRecord) -> tuple[str, str]:
    """Build deterministic prompt and assistant JSON target strings."""
    prompt = (
        f"<|im_start|>system\n{SYSTEM_PROMPT}<|im_end|>\n"
        f"<|im_start|>user\nInvoice Input:\n{record.raw_text}<|im_end|>\n"
        f"<|im_start|>assistant\n"
    )
    target = json.dumps(
        record.expected_output.model_dump(mode="json"),
        separators=(",", ":"),
    ) + "<|im_end|>"
    return prompt, target


def tokenize_and_mask_sample(
    record: DatasetRecord,
    tokenizer: TokenizerLike,
    max_seq_length: int = 1024,
) -> FormattedSample:
    """Tokenize prompt+target, mask prompt tokens with -100, and reject truncation of target."""
    prompt_text, target_text = format_chat_messages(record)
    prompt_ids = tokenizer.encode(prompt_text, add_special_tokens=False)
    target_ids = tokenizer.encode(target_text, add_special_tokens=False)

    total_len = len(prompt_ids) + len(target_ids)
    if total_len > max_seq_length:
        raise ValueError(
            f"Example {record.example_id} exceeds max_seq_length={max_seq_length} "
            f"(total_len={total_len}); refusing to truncate assistant target."
        )

    input_ids = prompt_ids + target_ids
    labels = [IGNORE_INDEX] * len(prompt_ids) + list(target_ids)
    attention_mask = [1] * len(input_ids)

    return FormattedSample(
        example_id=record.example_id,
        prompt_text=prompt_text,
        target_text=target_text,
        input_ids=input_ids,
        labels=labels,
        attention_mask=attention_mask,
    )


def verify_assistant_masking(sample: FormattedSample, tokenizer: TokenizerLike) -> dict[str, Any]:
    """Verify prompt tokens are masked (-100) and unmasked labels decode to target_text."""
    unmasked_ids = [
        tok_id
        for tok_id, lbl in zip(sample.input_ids, sample.labels, strict=True)
        if lbl != IGNORE_INDEX
    ]
    masked_count = sum(1 for lbl in sample.labels if lbl == IGNORE_INDEX)
    decoded_target = tokenizer.decode(unmasked_ids, skip_special_tokens=False)
    matches = decoded_target == sample.target_text
    return {
        "example_id": sample.example_id,
        "total_tokens": len(sample.input_ids),
        "masked_prompt_tokens": masked_count,
        "supervised_assistant_tokens": len(unmasked_ids),
        "decoded_matches_target": matches,
    }
