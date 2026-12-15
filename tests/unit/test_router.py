"""Unit tests for Phase 4 pre-inference features, routing policy, and router training."""

from __future__ import annotations

import pytest

from aegis.data.generator import generate_synthetic_records
from aegis.models.base import ModelAdapter, ModelRequest, ModelResponse, TokenUsage
from aegis.models.mock import MockModelAdapter
from aegis.models.rule_parser import RuleParserAdapter
from aegis.routing.features import (
    PRE_INFERENCE_FEATURE_NAMES,
    extract_pre_inference_features,
    features_to_vector,
)
from aegis.routing.policy import CandidateModelSpec, RoutingPolicy, route_and_execute
from aegis.routing.trainer import build_routing_dataset, train_and_evaluate_routers


class _BrokenJsonAdapter(ModelAdapter):
    @property
    def model_id(self) -> str:
        return "broken-json"

    @property
    def model_revision(self) -> str:
        return "broken-001"

    def generate(self, request: ModelRequest) -> ModelResponse:
        return ModelResponse(
            text="{not valid json",
            usage=TokenUsage(input_tokens=10, output_tokens=5),
            latency_ms=5.0,
            model_id=self.model_id,
            model_revision=self.model_revision,
            is_mock=True,
        )


def test_pre_inference_features_and_leakage_guard() -> None:
    feats = extract_pre_inference_features("Invoice INV-101 USD 100.00\nN/A", model_idx=1)
    assert set(feats.keys()) == set(PRE_INFERENCE_FEATURE_NAMES)
    vec = features_to_vector(feats)
    assert len(vec) == len(PRE_INFERENCE_FEATURE_NAMES)

    bad = dict(feats)
    bad["output_tokens"] = 50.0
    with pytest.raises(ValueError, match="leakage"):
        features_to_vector(bad)


def test_policy_handles_unhealthy_and_budget_exhaustion() -> None:
    small = CandidateModelSpec(
        name="small",
        adapter=MockModelAdapter(model_id="mock-small-v1"),
        cost_per_1k_input_tokens=0.001,
        cost_per_1k_output_tokens=0.002,
        base_latency_ms=20.0,
        healthy=False,
    )
    res_unhealthy = route_and_execute(
        "Invoice INV-1", [small], RoutingPolicy(), lambda f, c: 0.9
    )
    assert res_unhealthy.status == "abstained"
    assert res_unhealthy.route_reason == "no_healthy_candidates"

    small.healthy = True
    res_budget = route_and_execute(
        "Invoice INV-1",
        [small],
        RoutingPolicy(max_cost_usd=0.0, max_latency_ms=5.0),
        lambda f, c: 0.9,
    )
    assert res_budget.status == "abstained"
    assert res_budget.route_reason == "budget_exhausted"


def test_policy_bounded_single_fallback_and_abstention() -> None:
    broken1 = CandidateModelSpec(
        name="broken-cheap",
        adapter=_BrokenJsonAdapter(),
        cost_per_1k_input_tokens=0.0001,
        cost_per_1k_output_tokens=0.0001,
        base_latency_ms=10.0,
        model_idx=0,
    )
    good = CandidateModelSpec(
        name="good-fallback",
        adapter=RuleParserAdapter(),
        cost_per_1k_input_tokens=0.001,
        cost_per_1k_output_tokens=0.002,
        base_latency_ms=30.0,
        model_idx=1,
    )
    res = route_and_execute(
        "Invoice INV-101, dated 2026-01-15, Vendor Demo Supplies, USD, "
        "2 pens at 1.50 each, subtotal 3.00, tax 0.30, total 3.30.",
        [broken1, good],
        RoutingPolicy(quality_threshold=0.7, max_fallbacks=1),
        lambda f, c: 0.9 if c.name == "broken-cheap" else 0.85,
    )
    assert res.status == "ok"
    assert res.selected_model == "good-fallback"
    assert len(res.attempts) == 2
    assert "fallback_ok" in res.route_reason

    broken2 = CandidateModelSpec(
        name="broken-2",
        adapter=_BrokenJsonAdapter(),
        cost_per_1k_input_tokens=0.0005,
        cost_per_1k_output_tokens=0.0005,
        base_latency_ms=15.0,
        model_idx=1,
    )
    res_fail = route_and_execute(
        "Invoice INV-101",
        [broken1, broken2],
        RoutingPolicy(quality_threshold=0.7, max_fallbacks=1),
        lambda f, c: 0.8,
    )
    assert res_fail.status == "abstained"
    assert len(res_fail.attempts) == 2


def test_router_training_calibration_and_policy_comparison() -> None:
    records = generate_synthetic_records(num_synthetic=36, seed=42)
    train_recs = records[:24]
    val_recs = records[24:]
    candidates = [
        CandidateModelSpec(
            name="mock-small",
            adapter=MockModelAdapter(model_id="mock-small-v1"),
            cost_per_1k_input_tokens=0.0001,
            cost_per_1k_output_tokens=0.0002,
            base_latency_ms=40.0,
            model_idx=0,
        ),
        CandidateModelSpec(
            name="mock-teacher",
            adapter=MockModelAdapter(model_id="mock-teacher-v1"),
            cost_per_1k_input_tokens=0.0025,
            cost_per_1k_output_tokens=0.0100,
            base_latency_ms=250.0,
            model_idx=1,
        ),
    ]
    train_rows = build_routing_dataset(train_recs, candidates)
    val_rows = build_routing_dataset(val_recs, candidates)
    report, bundle = train_and_evaluate_routers(train_rows, val_rows, val_recs, candidates)

    assert "xgboost_calibrated" in report["classifier_comparison"]
    assert "brier_score" in report["classifier_comparison"]["xgboost_calibrated"]
    assert "auroc" in report["classifier_comparison"]["xgboost_calibrated"]
    assert "always_small" in report["policy_comparison_val"]
    assert "always_teacher" in report["policy_comparison_val"]
    assert "learned_router" in report["policy_comparison_val"]
    assert "calibrator" in bundle
