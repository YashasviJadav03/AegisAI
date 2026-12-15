"""End-to-end tests covering extraction, fallback, abstention, feedback, and reports."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from aegis.api.app import create_app
from aegis.config import AppSettings
from aegis.models.base import ModelAdapter, ModelRequest, ModelResponse, TokenUsage
from aegis.models.rule_parser import RuleParserAdapter
from aegis.routing.policy import CandidateModelSpec
from aegis.serving.orchestrator import InferenceOrchestrator
from aegis.serving.persistence import DatabaseStore


class _InvalidJsonAdapter(ModelAdapter):
    @property
    def model_id(self) -> str:
        return "invalid-json"

    @property
    def model_revision(self) -> str:
        return "inv-001"

    def generate(self, request: ModelRequest) -> ModelResponse:
        return ModelResponse(
            text="not json",
            usage=TokenUsage(input_tokens=4, output_tokens=2),
            latency_ms=1.0,
            model_id=self.model_id,
            model_revision=self.model_revision,
            is_mock=False,
        )


def test_e2e_extraction_fallback_abstention_feedback_and_reports(tmp_path: Path) -> None:
    db = DatabaseStore(f"sqlite:///{tmp_path / 'e2e.db'}")
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "eval_val.json").write_text(
        json.dumps({"split": "val", "models": {}}), encoding="utf-8"
    )

    orch = InferenceOrchestrator(
        candidates=[
            CandidateModelSpec(
                name="primary-invalid",
                adapter=_InvalidJsonAdapter(),
                cost_per_1k_input_tokens=0.0001,
                cost_per_1k_output_tokens=0.0001,
                base_latency_ms=5.0,
                model_idx=0,
            ),
            CandidateModelSpec(
                name="fallback-rule",
                adapter=RuleParserAdapter(),
                cost_per_1k_input_tokens=0.001,
                cost_per_1k_output_tokens=0.001,
                base_latency_ms=15.0,
                model_idx=1,
            ),
        ],
        router_bundle_path=tmp_path / "missing.pkl",
    )
    app = create_app(
        settings=AppSettings(mock_mode=False),
        orchestrator=orch,
        store=db,
        reports_dir=reports_dir,
    )
    client = TestClient(app)

    # 1. Extraction with fallback
    invoice = (
        "Invoice INV-1000, dated 2026-10-17, Vendor Demo Supplies, USD, "
        "5 binder clips pack at 3.00 each, subtotal 15.00, tax 0.75, total 15.75"
    )
    r_ok = client.post("/v1/extract", json={"text": invoice, "tenant_id": "e2e-tenant"})
    assert r_ok.status_code == 200
    data_ok = r_ok.json()
    assert data_ok["model"] == "fallback-rule"
    assert len(data_ok["attempts"]) == 2

    # 2. Feedback submission
    r_fb = client.post(
        "/v1/feedback",
        json={
            "request_id": data_ok["request_id"],
            "corrected_output": data_ok["output"],
            "rating": 5,
        },
    )
    assert r_fb.status_code == 202

    # 3. Abstention on budget exhaustion
    r_abs = client.post(
        "/v1/extract",
        json={
            "text": invoice,
            "policy": {"quality_threshold": 0.9, "max_latency_ms": 500, "max_cost_usd": 0.0},
        },
    )
    assert r_abs.status_code == 200
    assert r_abs.json()["status"] == "abstained"

    # 4. Reports & metrics display
    assert "eval_val" in client.get("/v1/experiments").json()["reports"]
    assert client.get("/v1/metrics/summary").json()["total_requests"] == 2
