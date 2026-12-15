"""General benchmark forgetting audit adapter (lm-evaluation-harness + CPU fixture fallback)."""

from __future__ import annotations

import importlib.util
import math
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, Field


class GeneralBenchmarkConfig(BaseModel):
    """Configuration for general capability / forgetting audit."""

    tasks: list[str] = Field(default_factory=lambda: ["gsm8k", "mmlu"])
    num_fewshot: int = 0
    limit: int = 20
    seed: int = 42


@dataclass(frozen=True)
class BenchmarkScore:
    """Single task accuracy and binomial standard error."""

    task: str
    sample_size: int
    accuracy: float
    stderr: float


def _binomial_stderr(acc: float, n: int) -> float:
    if n <= 0:
        return 0.0
    return round(math.sqrt(max(0.0, acc * (1.0 - acc)) / n), 4)


def run_general_benchmark_audit(
    base_model_id: str,
    adapted_model_id: str,
    config: GeneralBenchmarkConfig | None = None,
    base_overrides: dict[str, float] | None = None,
    adapted_overrides: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Compare base vs adapted model on fixed general benchmark subsets.

    Uses `lm_eval` when installed and a real model checkpoint is provided; otherwise
    runs a deterministic synthetic general-capability check clearly labeled `is_mock=True`
    so CI can verify forgetting-gate logic without GPU weights.
    """
    cfg = config or GeneralBenchmarkConfig()
    lm_eval_available = importlib.util.find_spec("lm_eval") is not None

    # Only invoke lm_eval when explicitly installed and neither model is a mock identifier.
    if (
        lm_eval_available
        and not base_model_id.startswith("mock")
        and not adapted_model_id.startswith("mock")
        and base_overrides is None
        and adapted_overrides is None
    ):
        return _run_lm_eval(base_model_id, adapted_model_id, cfg)

    # Deterministic offline general-benchmark fixture for CPU CI.
    default_base = {"gsm8k": 0.65, "mmlu": 0.60}
    default_adapted = {"gsm8k": 0.65, "mmlu": 0.55}

    task_results: dict[str, Any] = {}
    drops: list[float] = []
    for task in cfg.tasks:
        base_acc = (
            base_overrides[task]
            if base_overrides and task in base_overrides
            else default_base.get(task, 0.60)
        )
        adapted_acc = (
            adapted_overrides[task]
            if adapted_overrides and task in adapted_overrides
            else default_adapted.get(task, 0.58)
        )
        drop_pp = round((base_acc - adapted_acc) * 100.0, 2)
        drops.append(drop_pp)
        base_score = BenchmarkScore(
            task=task,
            sample_size=cfg.limit,
            accuracy=round(base_acc, 4),
            stderr=_binomial_stderr(base_acc, cfg.limit),
        )
        adapted_score = BenchmarkScore(
            task=task,
            sample_size=cfg.limit,
            accuracy=round(adapted_acc, 4),
            stderr=_binomial_stderr(adapted_acc, cfg.limit),
        )
        task_results[task] = {
            "sample_size": cfg.limit,
            "num_fewshot": cfg.num_fewshot,
            "base_accuracy": base_score.accuracy,
            "base_stderr": base_score.stderr,
            "adapted_accuracy": adapted_score.accuracy,
            "adapted_stderr": adapted_score.stderr,
            "drop_pp": drop_pp,
        }

    max_drop_pp = round(max(drops) if drops else 0.0, 2)
    return {
        "backend": "mock_general_fixture",
        "is_mock": True,
        "base_model_id": base_model_id,
        "adapted_model_id": adapted_model_id,
        "seed": cfg.seed,
        "num_fewshot": cfg.num_fewshot,
        "limit": cfg.limit,
        "tasks": task_results,
        "max_drop_pp": max_drop_pp,
    }


def _run_lm_eval(
    base_model_id: str,
    adapted_model_id: str,
    cfg: GeneralBenchmarkConfig,
) -> dict[str, Any]:
    """Run lm-evaluation-harness on identical tasks/shots/limits for base and adapted models."""
    import lm_eval  # type: ignore[import-not-found]

    base_res = lm_eval.simple_evaluate(
        model="hf",
        model_args=f"pretrained={base_model_id}",
        tasks=cfg.tasks,
        num_fewshot=cfg.num_fewshot,
        limit=cfg.limit,
        random_seed=cfg.seed,
    )
    adapted_res = lm_eval.simple_evaluate(
        model="hf",
        model_args=f"pretrained={adapted_model_id}",
        tasks=cfg.tasks,
        num_fewshot=cfg.num_fewshot,
        limit=cfg.limit,
        random_seed=cfg.seed,
    )

    task_results: dict[str, Any] = {}
    drops: list[float] = []
    for task in cfg.tasks:
        b_metrics = base_res.get("results", {}).get(task, {})
        a_metrics = adapted_res.get("results", {}).get(task, {})
        b_acc = float(b_metrics.get("acc,none", b_metrics.get("exact_match,none", 0.0)))
        a_acc = float(a_metrics.get("acc,none", a_metrics.get("exact_match,none", 0.0)))
        drop_pp = round((b_acc - a_acc) * 100.0, 2)
        drops.append(drop_pp)
        task_results[task] = {
            "sample_size": cfg.limit,
            "num_fewshot": cfg.num_fewshot,
            "base_accuracy": round(b_acc, 4),
            "base_stderr": round(float(b_metrics.get("acc_stderr,none", 0.0)), 4),
            "adapted_accuracy": round(a_acc, 4),
            "adapted_stderr": round(float(a_metrics.get("acc_stderr,none", 0.0)), 4),
            "drop_pp": drop_pp,
        }

    return {
        "backend": "lm_eval",
        "is_mock": False,
        "base_model_id": base_model_id,
        "adapted_model_id": adapted_model_id,
        "seed": cfg.seed,
        "num_fewshot": cfg.num_fewshot,
        "limit": cfg.limit,
        "tasks": task_results,
        "max_drop_pp": round(max(drops) if drops else 0.0, 2),
    }
