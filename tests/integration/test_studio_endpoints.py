"""Integration tests for Studio API extensions (Arena, Registry, Training, Samples, Safety)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from aegis.api.app import create_app
from aegis.config import AppSettings
from aegis.serving.persistence import DatabaseStore


def test_studio_api_endpoints(tmp_path: Path) -> None:
    db = DatabaseStore(f"sqlite:///{tmp_path / 'studio.db'}")
    app = create_app(settings=AppSettings(mock_mode=False), store=db)
    client = TestClient(app)

    # 1. Extract includes routing_details
    inv = (
        "Invoice INV-1000, dated 2026-10-17, Vendor Demo Supplies, USD, "
        "5 binder clips pack at 3.00 each, subtotal 15.00, tax 0.75, total 15.75"
    )
    r_ext = client.post("/v1/extract", json={"text": inv})
    assert r_ext.status_code == 200
    assert "candidate_scores" in r_ext.json()["routing_details"]

    # 2. Arena compare
    r_arena = client.post("/v1/arena/compare", json={"text": inv})
    assert r_arena.status_code == 200
    assert len(r_arena.json()["candidates"]) >= 1

    # 3. Registry & Training runs & Safety
    assert client.get("/v1/registry").status_code == 200
    assert client.get("/v1/training/runs").status_code == 200
    r_safe = client.get("/v1/safety/summary")
    assert r_safe.status_code == 200
    assert len(r_safe.json()["prompt_injection_challenges"]) >= 2

    # 4. Requests list
    r_reqs = client.get("/v1/requests?limit=10")
    assert r_reqs.status_code == 200
    assert len(r_reqs.json()["requests"]) == 1

    # 5. Dataset samples protects test split
    assert client.get("/v1/dataset/samples?split=test").status_code == 403
    r_val = client.get("/v1/dataset/samples?split=val&limit=2")
    assert r_val.status_code == 200
