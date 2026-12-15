"""Integration tests for Phase 0 FastAPI health and mock extraction endpoints."""

from fastapi.testclient import TestClient

from aegis.api.app import create_app


def test_health_and_ready() -> None:
    client = TestClient(create_app())
    r_health = client.get("/healthz")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"
    assert r_health.json()["mock_mode"] is True

    r_ready = client.get("/readyz")
    assert r_ready.status_code == 200
    assert r_ready.json()["status"] == "ready"


def test_mock_extract_endpoint() -> None:
    client = TestClient(create_app())
    payload = {
        "text": (
            "Invoice INV-101, dated 2026-01-15, Vendor Demo Supplies, USD, "
            "2 pens at 1.50 each, subtotal 3.00, tax 0.30, total 3.30"
        )
    }
    resp = client.post("/v1/extract", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_mock"] is True
    assert data["status"] == "ok"
    assert data["output"]["total_minor"] == 330
    assert data["attempts"][0]["validation_status"] == "valid"
