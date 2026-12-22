"""Budget-aware routing, bounded single fallback, and abstention policy."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from aegis.data.validators import check_arithmetic_consistency, validate_extraction_text
from aegis.models.base import ModelAdapter, ModelRequest, ModelResponse
from aegis.routing.features import extract_pre_inference_features


@dataclass
class CandidateModelSpec:
    """Metadata and adapter for a routable model candidate."""

    name: str
    adapter: ModelAdapter
    cost_per_1k_input_tokens: float
    cost_per_1k_output_tokens: float
    base_latency_ms: float
    healthy: bool = True
    model_idx: int = 0

    def estimate_cost_usd(self, est_input_tokens: float, est_output_tokens: float = 180.0) -> float:
        return round(
            (est_input_tokens / 1000.0) * self.cost_per_1k_input_tokens
            + (est_output_tokens / 1000.0) * self.cost_per_1k_output_tokens,
            6,
        )


@dataclass
class RoutingPolicy:
    """Online routing constraints and utility mode from request policy."""

    quality_threshold: float = 0.85
    max_latency_ms: float = 5000.0
    max_cost_usd: float = 0.05
    max_fallbacks: int = 1
    policy_mode: str = "balanced"  # quality_first | latency_first | cost_first | balanced


_POLICY_WEIGHTS: dict[str, tuple[float, float, float]] = {
    "quality_first": (0.80, 0.10, 0.10),
    "latency_first": (0.25, 0.65, 0.10),
    "cost_first": (0.25, 0.10, 0.65),
    "balanced": (0.50, 0.25, 0.25),
}


def compute_routing_utility(
    prob: float,
    base_latency_ms: float,
    est_cost_usd: float,
    max_latency_ms: float,
    max_cost_usd: float,
    policy_mode: str = "balanced",
) -> float:
    """Compute normalized utility = w_q * prob - w_l * norm_lat - w_c * norm_cost."""
    w_q, w_l, w_c = _POLICY_WEIGHTS.get(policy_mode, _POLICY_WEIGHTS["balanced"])
    norm_lat = min(1.0, base_latency_ms / max(1.0, max_latency_ms))
    norm_cost = min(1.0, est_cost_usd / max(1e-6, max_cost_usd)) if max_cost_usd > 0 else 0.0
    return round(w_q * prob - w_l * norm_lat - w_c * norm_cost, 6)


@dataclass
class AttemptTrace:
    """Single model attempt record."""

    model_name: str
    model_revision: str
    calibrated_score: float
    estimated_cost_usd: float
    actual_cost_usd: float
    latency_ms: float
    input_tokens: int
    output_tokens: int
    validation_passed: bool
    validation_errors: list[str] = field(default_factory=list)


@dataclass
class RoutingResult:
    """Outcome of routed extraction with trace."""

    status: str  # "ok" | "abstained"
    selected_model: str | None
    route_reason: str
    response: ModelResponse | None
    parsed_output: dict[str, Any] | None
    attempts: list[AttemptTrace]
    total_latency_ms: float
    total_cost_usd: float
    pre_inference_features: dict[str, float] = field(default_factory=dict)
    candidate_scores: list[dict[str, Any]] = field(default_factory=list)


def _actual_cost_usd(spec: CandidateModelSpec, resp: ModelResponse) -> float:
    return round(
        (resp.usage.input_tokens / 1000.0) * spec.cost_per_1k_input_tokens
        + (resp.usage.output_tokens / 1000.0) * spec.cost_per_1k_output_tokens,
        6,
    )


def _validate_response(resp: ModelResponse) -> tuple[bool, dict[str, Any] | None, list[str]]:
    val_res = validate_extraction_text(resp.text)
    if not val_res.is_schema_valid or val_res.parsed is None:
        return False, None, list(val_res.errors)
    arith_errors = check_arithmetic_consistency(val_res.parsed)
    if arith_errors and val_res.parsed.status.value != "invalid":
        return False, val_res.parsed.model_dump(mode="json"), arith_errors
    return True, val_res.parsed.model_dump(mode="json"), []


def route_and_execute(
    text: str,
    candidates: list[CandidateModelSpec],
    policy: RoutingPolicy,
    scorer: Callable[[dict[str, float], CandidateModelSpec], float],
    seed: int = 42,
) -> RoutingResult:
    """Select cheapest eligible model meeting quality/budget, with at most one fallback."""
    if not candidates:
        return RoutingResult(
            status="abstained",
            selected_model=None,
            route_reason="no_candidates_configured",
            response=None,
            parsed_output=None,
            attempts=[],
            total_latency_ms=0.0,
            total_cost_usd=0.0,
        )

    healthy = [c for c in candidates if c.healthy]
    if not healthy:
        return RoutingResult(
            status="abstained",
            selected_model=None,
            route_reason="no_healthy_candidates",
            response=None,
            parsed_output=None,
            attempts=[],
            total_latency_ms=0.0,
            total_cost_usd=0.0,
        )

    scored: list[tuple[CandidateModelSpec, float, float]] = []
    candidate_scores: list[dict[str, Any]] = []
    pre_feats: dict[str, float] = {}
    for c in healthy:
        feats = extract_pre_inference_features(text, model_idx=c.model_idx)
        if not pre_feats:
            pre_feats = {k: v for k, v in feats.items() if k != "model_idx"}
        est_cost = c.estimate_cost_usd(feats["estimated_tokens"])
        within_budget = (
            est_cost <= policy.max_cost_usd and c.base_latency_ms <= policy.max_latency_ms
        )
        prob = float(scorer(feats, c))
        candidate_scores.append(
            {
                "name": c.name,
                "model_idx": c.model_idx,
                "calibrated_probability": round(prob, 4),
                "estimated_cost_usd": est_cost,
                "base_latency_ms": c.base_latency_ms,
                "within_budget": within_budget,
                "meets_quality_threshold": prob >= policy.quality_threshold,
            }
        )
        if within_budget:
            scored.append((c, prob, est_cost))

    if not scored:
        return RoutingResult(
            status="abstained",
            selected_model=None,
            route_reason="budget_exhausted",
            response=None,
            parsed_output=None,
            attempts=[],
            total_latency_ms=0.0,
            total_cost_usd=0.0,
        )

    eligible = [item for item in scored if item[1] >= policy.quality_threshold]
    if eligible:
        eligible.sort(
            key=lambda x: -compute_routing_utility(
                x[1],
                x[0].base_latency_ms,
                x[2],
                policy.max_latency_ms,
                policy.max_cost_usd,
                policy.policy_mode,
            )
        )
        primary_spec, primary_prob, primary_est_cost = eligible[0]
        route_reason = f"utility_{policy.policy_mode}_eligible"
    else:
        scored.sort(key=lambda x: (-x[1], x[2]))
        primary_spec, primary_prob, primary_est_cost = scored[0]
        route_reason = "best_allowed_below_threshold"

    attempts: list[AttemptTrace] = []
    total_latency = 0.0
    total_cost = 0.0

    # Primary attempt
    resp = primary_spec.adapter.generate(ModelRequest(text=text, seed=seed))
    actual_cost = _actual_cost_usd(primary_spec, resp)
    total_latency += resp.latency_ms
    total_cost += actual_cost
    valid, parsed, errs = _validate_response(resp)
    attempts.append(
        AttemptTrace(
            model_name=primary_spec.name,
            model_revision=resp.model_revision,
            calibrated_score=round(primary_prob, 4),
            estimated_cost_usd=primary_est_cost,
            actual_cost_usd=actual_cost,
            latency_ms=resp.latency_ms,
            input_tokens=resp.usage.input_tokens,
            output_tokens=resp.usage.output_tokens,
            validation_passed=valid,
            validation_errors=errs,
        )
    )
    if valid:
        return RoutingResult(
            status="ok",
            selected_model=primary_spec.name,
            route_reason=route_reason,
            response=resp,
            parsed_output=parsed,
            attempts=attempts,
            total_latency_ms=round(total_latency, 3),
            total_cost_usd=round(total_cost, 6),
            pre_inference_features=pre_feats,
            candidate_scores=candidate_scores,
        )

    # Bounded single fallback
    remaining_budget = policy.max_cost_usd - total_cost
    remaining_latency = policy.max_latency_ms - total_latency
    fallback_pool = [
        item
        for item in scored
        if item[0].name != primary_spec.name
        and item[2] <= remaining_budget
        and item[0].base_latency_ms <= remaining_latency
    ]
    if policy.max_fallbacks >= 1 and fallback_pool:
        fallback_pool.sort(key=lambda x: (-x[1], x[2]))
        fb_spec, fb_prob, fb_est_cost = fallback_pool[0]
        fb_resp = fb_spec.adapter.generate(ModelRequest(text=text, seed=seed))
        fb_actual_cost = _actual_cost_usd(fb_spec, fb_resp)
        total_latency += fb_resp.latency_ms
        total_cost += fb_actual_cost
        fb_valid, fb_parsed, fb_errs = _validate_response(fb_resp)
        attempts.append(
            AttemptTrace(
                model_name=fb_spec.name,
                model_revision=fb_resp.model_revision,
                calibrated_score=round(fb_prob, 4),
                estimated_cost_usd=fb_est_cost,
                actual_cost_usd=fb_actual_cost,
                latency_ms=fb_resp.latency_ms,
                input_tokens=fb_resp.usage.input_tokens,
                output_tokens=fb_resp.usage.output_tokens,
                validation_passed=fb_valid,
                validation_errors=fb_errs,
            )
        )
        if fb_valid:
            return RoutingResult(
                status="ok",
                selected_model=fb_spec.name,
                route_reason=f"{route_reason}->fallback_ok",
                response=fb_resp,
                parsed_output=fb_parsed,
                attempts=attempts,
                total_latency_ms=round(total_latency, 3),
                total_cost_usd=round(total_cost, 6),
                pre_inference_features=pre_feats,
                candidate_scores=candidate_scores,
            )

    return RoutingResult(
        status="abstained",
        selected_model=None,
        route_reason=f"{route_reason}->validation_failed_abstained",
        response=resp,
        parsed_output=None,
        attempts=attempts,
        total_latency_ms=round(total_latency, 3),
        total_cost_usd=round(total_cost, 6),
        pre_inference_features=pre_feats,
        candidate_scores=candidate_scores,
    )
