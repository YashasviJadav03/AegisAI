"""Integration tests for Phase 5 serving orchestration, persistence, cache, and API."""

from __future__ import annotations

import time
from pathlib import Path

from fastapi.testclient import TestClient

from aegis.api.app import create_app
from aegis.config import AppSettings
from aegis.models.base import ModelAdapter, ModelRequest, ModelResponse, TokenUsage
from aegis.models.rule_parser import RuleParserAdapter
from aegis.routing.policy import CandidateModelSpec
from aegis.serving.cache import build_exact_cache_key
from aegis.serving.orchestrator import InferenceOrchestrator
from aegis.serving.persistence import DatabaseStore


class _BadAdapter(ModelAdapter):
    @property
    def model_id(self) -> str:
        return "bad-model"

    @property
    def model_revision(self) -> str:
        return "bad-001"

    def generate(self, request: ModelRequest) -> ModelResponse:
        return ModelResponse(
            text="{broken",
            usage=TokenUsage(input_tokens=5, output_tokens=2),
            latency_ms=2.0,
            model_id=self.model_id,
            model_revision=self.model_revision,
            is_mock=False,
        )


class _SlowAdapter(ModelAdapter):
    @property
    def model_id(self) -> str:
        return "slow-model"

    @property
    def model_revision(self) -> str:
        return "slow-001"

    def generate(self, request: ModelRequest) -> ModelResponse:
        time.sleep(0.25)
        return RuleParserAdapter().generate(request)


def test_real_rule_parser_extract_persistence_and_feedback(tmp_path: Path) -> None:
    db = DatabaseStore(f"sqlite:///{tmp_path / 'test.db'}")
    cfg = AppSettings(mock_mode=False, database_url=f"sqlite:///{tmp_path / 'test.db'}")
    app = create_app(settings=cfg, store=db)
    client = TestClient(app)

    invoice = (
        "Invoice INV-1000, dated 2026-10-17, Vendor Demo Supplies, USD, "
        "5 binder clips pack at 3.00 each, subtotal 15.00, tax 0.75, total 15.75"
    )
    resp = client.post("/v1/extract", json={"text": invoice, "tenant_id": "tenant-a"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["is_mock"] is False
    assert body["status"] == "ok"
    assert body["output"]["line_items"][0]["amount_minor"] == 1500

    req_id = body["request_id"]
    trace = client.get(f"/v1/requests/{req_id}")
    assert trace.status_code == 200
    trace_json = trace.json()
    assert "raw_text" not in trace_json
    assert len(trace_json["input_hash"]) == 64

    fb = client.post(
        "/v1/feedback",
        json={"request_id": req_id, "corrected_output": body["output"], "rating": 5},
    )
    assert fb.status_code == 202
    assert fb.json()["quarantined"] is True

    summary = client.get("/v1/metrics/summary")
    assert summary.status_code == 200
    assert summary.json()["total_requests"] == 1

    models = client.get("/v1/models")
    assert models.status_code == 200
    assert len(models.json()["models"]) >= 1

    exps = client.get("/v1/experiments")
    assert exps.status_code == 200
    assert "reports" in exps.json()


def test_fallback_on_schema_failure_and_cache_isolation(tmp_path: Path) -> None:
    db = DatabaseStore(f"sqlite:///{tmp_path / 'fb.db'}")
    orch = InferenceOrchestrator(
        candidates=[
            CandidateModelSpec(
                name="bad-primary",
                adapter=_BadAdapter(),
                cost_per_1k_input_tokens=0.0001,
                cost_per_1k_output_tokens=0.0001,
                base_latency_ms=5.0,
                model_idx=0,
            ),
            CandidateModelSpec(
                name="rule-fallback",
                adapter=RuleParserAdapter(),
                cost_per_1k_input_tokens=0.001,
                cost_per_1k_output_tokens=0.001,
                base_latency_ms=10.0,
                model_idx=1,
            ),
        ],
        router_bundle_path=tmp_path / "missing.pkl",
    )
    app = create_app(settings=AppSettings(mock_mode=False), orchestrator=orch, store=db)
    client = TestClient(app)

    invoice = (
        "Invoice INV-777, dated 2026-03-01, Vendor Beta LLC, USD, "
        "1 lamp at 10.00 each, subtotal 10.00, tax 1.00, total 11.00"
    )
    r1 = client.post("/v1/extract", json={"text": invoice, "tenant_id": "t1"})
    assert r1.status_code == 200
    assert r1.json()["model"] == "rule-fallback"
    assert len(r1.json()["attempts"]) == 2
    assert r1.json()["cache_hit"] is False

    r2 = client.post("/v1/extract", json={"text": invoice, "tenant_id": "t1"})
    assert r2.status_code == 200
    assert r2.json()["cache_hit"] is True

    k1 = build_exact_cache_key(invoice, "1.0.0", "v1", "m", {}, "t1")
    k2 = build_exact_cache_key(invoice, "1.0.0", "v1", "m", {}, "t2")
    assert k1 != k2


def test_timeout_504_and_unavailable_503(tmp_path: Path) -> None:
    db = DatabaseStore(f"sqlite:///{tmp_path / 'err.db'}")
    slow_orch = InferenceOrchestrator(
        candidates=[
            CandidateModelSpec(
                name="slow",
                adapter=_SlowAdapter(),
                cost_per_1k_input_tokens=0.0001,
                cost_per_1k_output_tokens=0.0001,
                base_latency_ms=10.0,
                model_idx=0,
            )
        ],
        router_bundle_path=tmp_path / "missing.pkl",
    )
    app_timeout = create_app(
        settings=AppSettings(mock_mode=False, default_deadline_ms=50),
        orchestrator=slow_orch,
        store=db,
    )
    c_timeout = TestClient(app_timeout)
    r_to = c_timeout.post("/v1/extract", json={"text": "Invoice INV-1 total 1.00"})
    assert r_to.status_code == 504

    unhealthy_orch = InferenceOrchestrator(
        candidates=[
            CandidateModelSpec(
                name="down",
                adapter=RuleParserAdapter(),
                cost_per_1k_input_tokens=0.0001,
                cost_per_1k_output_tokens=0.0001,
                base_latency_ms=10.0,
                healthy=False,
            )
        ],
        router_bundle_path=tmp_path / "missing.pkl",
    )
    app_down = create_app(
        settings=AppSettings(mock_mode=False),
        orchestrator=unhealthy_orch,
        store=db,
    )
    c_down = TestClient(app_down)
    assert c_down.get("/readyz").status_code == 503
    assert c_down.post("/v1/extract", json={"text": "Invoice INV-1"}).status_code == 503
