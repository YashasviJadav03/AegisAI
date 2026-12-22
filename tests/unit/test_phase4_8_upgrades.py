"""Unit & integration tests for Phase 4-8 upgrades (ECE, utility policies, lifecycle, SSE)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from aegis.api.app import create_app
from aegis.config import AppSettings
from aegis.data.generator import generate_synthetic_records
from aegis.evaluation.registry import ModelLifecycleState
from aegis.models.mock import MockModelAdapter
from aegis.models.rule_parser import RuleParserAdapter
from aegis.routing.policy import CandidateModelSpec, RoutingPolicy, route_and_execute
from aegis.routing.trainer import build_routing_dataset, train_and_evaluate_routers
from aegis.serving.persistence import DatabaseStore


def test_utility_policy_modes_and_lifecycle_states() -> None:
    assert ModelLifecycleState.APPROVED.value == "approved"
    assert ModelLifecycleState.DEPRECATED.value == "deprecated"

    small = CandidateModelSpec(
        name="fast-cheap",
        adapter=MockModelAdapter(model_id="mock-small-v1"),
        cost_per_1k_input_tokens=0.0001,
        cost_per_1k_output_tokens=0.0002,
        base_latency_ms=10.0,
        model_idx=0,
    )
    strong = CandidateModelSpec(
        name="slow-accurate",
        adapter=RuleParserAdapter(),
        cost_per_1k_input_tokens=0.005,
        cost_per_1k_output_tokens=0.01,
        base_latency_ms=200.0,
        model_idx=1,
    )
    inv = (
        "Invoice INV-1000, dated 2026-10-17, Vendor Demo Supplies, USD, "
        "5 binder clips pack at 3.00 each, subtotal 15.00, tax 0.75, total 15.75"
    )

    res_quality = route_and_execute(
        inv,
        [small, strong],
        RoutingPolicy(quality_threshold=0.7, policy_mode="quality_first"),
        lambda f, c: 0.75 if c.name == "fast-cheap" else 0.99,
    )
    assert res_quality.selected_model == "slow-accurate"

    res_cost = route_and_execute(
        inv,
        [small, strong],
        RoutingPolicy(quality_threshold=0.7, policy_mode="cost_first"),
        lambda f, c: 0.90 if c.name == "fast-cheap" else 0.92,
    )
    assert res_cost.selected_model == "fast-cheap"


def test_router_trainer_computes_ece() -> None:
    recs = generate_synthetic_records(num_synthetic=24, seed=42)
    cands = [
        CandidateModelSpec(
            name="mock-small",
            adapter=MockModelAdapter(model_id="mock-small-v1"),
            cost_per_1k_input_tokens=0.0001,
            cost_per_1k_output_tokens=0.0002,
            base_latency_ms=20.0,
            model_idx=0,
        ),
        CandidateModelSpec(
            name="rule-parser",
            adapter=RuleParserAdapter(),
            cost_per_1k_input_tokens=0.0002,
            cost_per_1k_output_tokens=0.0004,
            base_latency_ms=40.0,
            model_idx=1,
        ),
    ]
    tr = build_routing_dataset(recs[:16], cands)
    va = build_routing_dataset(recs[16:], cands)
    report, _ = train_and_evaluate_routers(tr, va, recs[16:], cands)
    assert "ece" in report["classifier_comparison"]["xgboost_calibrated"]


def test_extract_provenance_and_stream_endpoint(tmp_path: Path) -> None:
    db = DatabaseStore(f"sqlite:///{tmp_path / 'stream.db'}")
    app = create_app(settings=AppSettings(mock_mode=False), store=db)
    client = TestClient(app)

    inv = (
        "Invoice INV-1000, dated 2026-10-17, Vendor Demo Supplies, USD, "
        "5 binder clips pack at 3.00 each, subtotal 15.00, tax 0.75, total 15.75"
    )
    r = client.post("/v1/extract", json={"text": inv, "policy": {"policy_mode": "balanced"}})
    assert r.status_code == 200
    body = r.json()
    assert body["execution_mode"] == "real"
    assert body["backend"] == "rule_parser"

    r_stream = client.post("/v1/extract/stream", json={"text": inv})
    assert r_stream.status_code == 200
    assert "event: routing" in r_stream.text
    assert "event: result" in r_stream.text
