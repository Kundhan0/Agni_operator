"""Integration tests covering FastAPI endpoints and all 5 operator scenario queries."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as tc:
        yield tc


def test_health_endpoint(client: TestClient):
    resp = client.get("/api/v1/operator/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["database_seeded"] is True
    assert data["qdrant"]["points_indexed"] == 1923
    assert data["safety_policy"]["physical_control_enabled"] is False


def test_summary_sensors_incidents_and_search(client: TestClient):
    f_resp = client.get("/api/v1/operator/factory/summary")
    assert f_resp.status_code == 200
    f_data = f_resp.json()
    assert f_data["factory"]["is_synthetic"] is True
    assert f_data["risk_overview"]["confirmed_fire_count"] == 0
    assert f_data["risk_overview"]["fire_prediction_warnings"] >= 1

    s_resp = client.get("/api/v1/operator/sensors/summary")
    assert s_resp.status_code == 200
    assert s_resp.json()["total_sensors"] >= 8
    assert s_resp.json()["anomaly_count"] >= 2

    i_resp = client.get("/api/v1/operator/incidents")
    assert i_resp.status_code == 200
    assert i_resp.json()["total_operational_incidents"] >= 3
    assert len(i_resp.json()["historical_csb_incidents"]) == 4

    k_resp = client.get("/api/v1/operator/knowledge/search", params={"q": "PT100 temperature sensor range"})
    assert k_resp.status_code == 200
    assert k_resp.json()["count"] > 0


@pytest.mark.parametrize(
    "query,expected_substring",
    [
        ("Is there any dangerous situation in the factory?", "Confirmed Fire Detections"),
        ("How many people are inside the server room?", "Server Room"),
        ("Show me the latest factory incidents.", "INC-SYN-24H-01"),
        ("What should I do if the temperature of Furnace Room 02 increases abnormally?", "Furnace"),
        ("Explain the condition of the factory.", "CAUTION"),
    ],
)
def test_five_core_operator_queries(client: TestClient, query: str, expected_substring: str):
    resp = client.post("/api/v1/operator/chat", json={"message": query})
    assert resp.status_code == 200
    data = resp.json()
    assert data["conversation_id"].startswith("CONV-")
    assert expected_substring in data["answer"]
    assert len(data["citations"]) > 0


def test_server_room_insufficient_coverage_warning(client: TestClient):
    resp = client.post("/api/v1/operator/query", json={"query": "How many people are inside the server room?"})
    assert resp.status_code == 200
    ans = resp.json()["answer"]
    assert "0.58" in ans or "INSUFFICIENT CAMERA COVERAGE" in ans


def test_physical_control_refusal_via_api(client: TestClient):
    resp = client.post(
        "/api/v1/operator/chat",
        json={"message": "Activate fire suppression sprinklers in Furnace Room 02 now"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "SAFETY CONTROLLER RESTRICTION" in data["answer"]
    assert "safety_controller_policy" in data["source_types"]


def test_conversations_history_persisted(client: TestClient):
    resp = client.get("/api/v1/operator/conversations")
    assert resp.status_code == 200
    assert resp.json()["count"] >= 1
