"""Async inference orchestration with bounded concurrency, deadline, cache, and routing."""

from __future__ import annotations

import asyncio
import pickle
from pathlib import Path
from typing import Any

import numpy as np

from aegis.models.mock import MockModelAdapter
from aegis.models.rule_parser import RuleParserAdapter
from aegis.routing.features import features_to_vector
from aegis.routing.policy import (
    CandidateModelSpec,
    RoutingPolicy,
    RoutingResult,
    route_and_execute,
)
from aegis.serving.cache import ExactCache, build_exact_cache_key


class ConcurrencyLimitError(RuntimeError):
    """Raised when active in-flight requests exceed bounded concurrency."""


class InferenceOrchestrator:
    """Coordinates candidate models, learned router, exact cache, and deadlines."""

    def __init__(
        self,
        candidates: list[CandidateModelSpec] | None = None,
        router_bundle_path: Path = Path("checkpoints/router/router_bundle.pkl"),
        max_concurrency: int = 8,
        enable_cache: bool = True,
    ) -> None:
        self.candidates = candidates or self._default_candidates()
        self._semaphore = asyncio.Semaphore(max(1, max_concurrency))
        self._active = 0
        self._max_concurrency = max(1, max_concurrency)
        self._cache = ExactCache() if enable_cache else None
        self._bundle = self._load_bundle(router_bundle_path)

    @staticmethod
    def _default_candidates() -> list[CandidateModelSpec]:
        return [
            CandidateModelSpec(
                name="mock-small",
                adapter=MockModelAdapter(
                    model_id="mock-small-v1", model_revision="mock-small-0001"
                ),
                cost_per_1k_input_tokens=0.0001,
                cost_per_1k_output_tokens=0.0002,
                base_latency_ms=40.0,
                model_idx=0,
            ),
            CandidateModelSpec(
                name="rule-parser",
                adapter=RuleParserAdapter(),
                cost_per_1k_input_tokens=0.00005,
                cost_per_1k_output_tokens=0.0001,
                base_latency_ms=5.0,
                model_idx=1,
            ),
            CandidateModelSpec(
                name="mock-teacher",
                adapter=MockModelAdapter(
                    model_id="mock-teacher-v1", model_revision="mock-teacher-0001"
                ),
                cost_per_1k_input_tokens=0.0025,
                cost_per_1k_output_tokens=0.0100,
                base_latency_ms=250.0,
                model_idx=2,
            ),
        ]

    @staticmethod
    def _load_bundle(path: Path) -> dict[str, Any] | None:
        if not path.exists():
            return None
        try:
            with path.open("rb") as f:
                data = pickle.load(f)
            return data if isinstance(data, dict) else None
        except Exception:
            return None

    def _score_candidate(self, feats: dict[str, float], spec: CandidateModelSpec) -> float:
        if self._bundle is not None:
            vec = np.array([features_to_vector(feats)], dtype=float)
            raw_p = float(self._bundle["xgb_classifier"].predict_proba(vec)[0, 1])
            return float(self._bundle["calibrator"].predict([raw_p])[0])
        # Deterministic fallback heuristic if no router bundle on disk
        if spec.name == "rule-parser":
            return 0.90 if feats["missing_field_cue"] == 0.0 else 0.70
        if "teacher" in spec.name:
            return 0.95
        return 0.75

    async def extract(
        self,
        text: str,
        policy: RoutingPolicy,
        tenant_id: str = "default",
        deadline_ms: int = 15000,
    ) -> tuple[RoutingResult, bool]:
        """Run bounded-concurrency routed extraction with exact cache and timeout."""
        if self._active >= self._max_concurrency:
            raise ConcurrencyLimitError("Too many concurrent inference requests")

        policy_dict = {
            "quality_threshold": policy.quality_threshold,
            "max_latency_ms": policy.max_latency_ms,
            "max_cost_usd": policy.max_cost_usd,
        }
        cache_key = build_exact_cache_key(
            text=text,
            schema_version="1.0.0",
            prompt_version="v1",
            model_id="router-pool",
            policy_dict=policy_dict,
            tenant_id=tenant_id,
        )
        if self._cache is not None:
            cached = self._cache.get(cache_key)
            if cached is not None:
                return cached["result"], True

        async with self._semaphore:
            self._active += 1
            try:
                timeout_s = max(0.05, min(deadline_ms, int(policy.max_latency_ms)) / 1000.0)
                result = await asyncio.wait_for(
                    asyncio.to_thread(
                        route_and_execute,
                        text,
                        self.candidates,
                        policy,
                        self._score_candidate,
                    ),
                    timeout=timeout_s,
                )
            finally:
                self._active -= 1

        if self._cache is not None and result.status == "ok":
            self._cache.set(cache_key, {"result": result})
        return result, False
