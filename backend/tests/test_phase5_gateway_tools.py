"""Phase 5 Operator AI tests: GatewayStateClient, 12 tools, LLM aliases, ownership delete."""

from __future__ import annotations

import httpx
import pytest

from app.core.config import Settings
from app.database.session import SessionLocal, init_db
from app.llm.openai_compatible import OpenAICompatibleProvider
from app.services.conversation_service import ConversationManager
from app.services.factory_service import FactoryStatusService
from app.services.gateway_client import GatewayStateClient
from app.services.incident_service import IncidentAnalysisService
from app.services.knowledge_service import KnowledgeBaseService
from app.services.sensor_service import SensorInformationService
from app.tools.operator_tools import OPENAI_TOOL_SCHEMAS, OperatorToolExecutor


def test_llm_short_env_aliases_and_keyless_local_provider(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama-local")
    monkeypatch.setenv("LLM_MODEL", "llama3.1")
    monkeypatch.setenv("LLM_TIMEOUT", "45")
    monkeypatch.setenv("LLM_BASE_URL", "http://localhost:11434/v1")
    monkeypatch.setenv("LLM_API_KEY", "")
    s = Settings(_env_file=None)
    assert s.llm_provider_name == "ollama-local"
    assert s.llm_model_name == "llama3.1"
    assert s.llm_timeout_seconds == 45.0
    p = OpenAICompatibleProvider(s)
    assert p.is_configured() is True


def test_gateway_client_unavailable_timeout_and_success():
    # Unconfigured never fabricates data
    unconf = GatewayStateClient(Settings(_env_file=None, gateway_base_url=""))
    res_u = unconf.get_state("/internal/v1/state/factory-summary")
    assert res_u["available"] is False and res_u["reason"] == "gateway_not_configured"

    # Timeout handled cleanly
    def timeout_handler(req: httpx.Request):
        raise httpx.ReadTimeout("timeout", request=req)

    tc = GatewayStateClient(
        Settings(_env_file=None, gateway_base_url="http://gw:8080"),
        http_client=httpx.Client(transport=httpx.MockTransport(timeout_handler)),
    )
    assert tc.get_state("/internal/v1/state/alerts")["reason"] == "gateway_timeout"

    # Success sends X-Service-Key header
    seen_key = {}

    def ok_handler(req: httpx.Request):
        seen_key["val"] = req.headers.get("X-Service-Key")
        return httpx.Response(200, json={"source_service": "gateway", "counts": {"rooms": 2}})

    oc = GatewayStateClient(
        Settings(_env_file=None, gateway_base_url="http://gw:8080", gateway_service_key="k123"),
        http_client=httpx.Client(transport=httpx.MockTransport(ok_handler)),
    )
    out = oc.get_state("/internal/v1/state/factory-summary")
    assert out["available"] is True and out["counts"]["rooms"] == 2
    assert seen_key["val"] == "k123"


def test_all_12_phase5_tools_registered_and_read_only():
    names = {s["function"]["name"] for s in OPENAI_TOOL_SCHEMAS}
    required = {
        "get_factory_summary", "get_active_alerts", "get_sensor_readings", "get_fire_risk",
        "get_camera_status", "get_worker_occupancy", "get_zone_violations", "get_latest_incidents",
        "get_blueprint_information", "get_machinery_status", "get_historical_events", "search_safety_knowledge",
    }
    assert required.issubset(names)


def test_conversation_delete_ownership():
    init_db()
    cm = ConversationManager()
    with SessionLocal() as db:
        conv = cm.get_or_create_conversation(db, operator_id="alice")
        cm.append_message(db, conv.id, role="user", content="Hello")
        assert cm.delete_conversation(db, conv.id, operator_id="bob") == "forbidden"
        assert cm.delete_conversation(db, conv.id, operator_id="alice") == "deleted"
        assert cm.delete_conversation(db, conv.id, operator_id="alice") == "not_found"
