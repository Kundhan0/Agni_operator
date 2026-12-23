"""Tool schemas and safe read-only tool executor for AGNI-OPERATOR."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.services.factory_service import FactoryStatusService
from app.services.gateway_client import GatewayStateClient
from app.services.incident_service import IncidentAnalysisService
from app.services.knowledge_service import KnowledgeBaseService
from app.services.sensor_service import SensorInformationService

OPENAI_TOOL_SCHEMAS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_factory_safety_summary",
            "description": "Retrieve factory risk overview, sensor anomalies, machinery status, fire predictions vs confirmed fire detections, restricted zones, and latest blueprint.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_zone_occupancy",
            "description": "Check worker occupancy, occupancy limits, camera coverage, and tracking confidence for a room or zone (e.g. 'Server Room', 'Furnace Room 02', 'ZONE-C2').",
            "parameters": {
                "type": "object",
                "properties": {
                    "room_query": {"type": "string", "description": "Room name or zone code to inspect."},
                },
                "required": ["room_query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_recent_incidents",
            "description": "Retrieve recent plant incident fixtures and verified historical CSB industrial incident summaries.",
            "parameters": {
                "type": "object",
                "properties": {
                    "severity": {"type": "string", "description": "Optional severity filter: low, medium, high, critical"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_sensor_telemetry_and_specs",
            "description": "Retrieve sensor readings, anomaly flags, operating ranges, and verified datasheet specifications.",
            "parameters": {
                "type": "object",
                "properties": {
                    "zone_filter": {"type": "string", "description": "Optional zone code such as ZONE-F02 or ZONE-A2"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_emergency_procedures",
            "description": "Retrieve verified emergency response and escalation procedures from the operational safety database.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic_query": {"type": "string", "description": "Hazard keyword such as furnace, thermal, fire, or evacuation"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_safety_knowledge_base",
            "description": "Perform semantic RAG search across verified industrial safety regulations (DGFASLI, OSHWC, OSHA, NDMA), sensor datasheets, and CSB incident reports.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Semantic search query"},
                    "category": {
                        "type": "string",
                        "enum": ["industrial_safety", "fire_emergency", "machinery", "sensors", "incident_reports", "operational_knowledge"],
                    },
                    "top_k": {"type": "integer", "default": 5},
                },
                "required": ["query"],
            },
        },
    },
    {"type": "function", "function": {"name": "get_factory_summary", "description": "Live factory overview from AGNI Gateway.", "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "get_active_alerts", "description": "Active Vision and Fire AI advisory alerts from AGNI Gateway.", "parameters": {"type": "object", "properties": {"limit": {"type": "integer", "default": 25}}}}},
    {"type": "function", "function": {"name": "get_sensor_readings", "description": "Latest sensor readings and OOD flags from AGNI Gateway.", "parameters": {"type": "object", "properties": {"zone": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "get_fire_risk", "description": "Latest PURVA/NETRA fire risk assessments and detections from AGNI Gateway.", "parameters": {"type": "object", "properties": {"location_id": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "get_camera_status", "description": "Registered camera status from AGNI Gateway.", "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "get_worker_occupancy", "description": "Live worker occupancy per room from AGNI Gateway.", "parameters": {"type": "object", "properties": {"room_query": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "get_zone_violations", "description": "Restricted-zone entry events from AGNI Gateway.", "parameters": {"type": "object", "properties": {"limit": {"type": "integer", "default": 25}}}}},
    {"type": "function", "function": {"name": "get_latest_incidents", "description": "Latest unified incidents from AGNI Gateway.", "parameters": {"type": "object", "properties": {"limit": {"type": "integer", "default": 25}}}}},
    {"type": "function", "function": {"name": "get_blueprint_information", "description": "Latest blueprint metadata, floors, exits, and image URL from AGNI Gateway.", "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "get_machinery_status", "description": "Latest machinery and vehicle spatial observations from AGNI Gateway.", "parameters": {"type": "object", "properties": {"limit": {"type": "integer", "default": 25}}}}},
    {"type": "function", "function": {"name": "get_historical_events", "description": "Chronological historical events from AGNI Gateway.", "parameters": {"type": "object", "properties": {"hours": {"type": "integer", "default": 24}, "limit": {"type": "integer", "default": 50}}}}},
    {"type": "function", "function": {"name": "search_safety_knowledge", "description": "Alias for semantic RAG safety knowledge search.", "parameters": {"type": "object", "properties": {"query": {"type": "string"}, "category": {"type": "string"}, "top_k": {"type": "integer", "default": 5}}, "required": ["query"]}}},
]


class OperatorToolExecutor:
    """Executes strictly read-only advisory tools against DB services and Qdrant RAG."""

    def __init__(
        self,
        factory_service: FactoryStatusService,
        sensor_service: SensorInformationService,
        incident_service: IncidentAnalysisService,
        knowledge_service: KnowledgeBaseService,
        gateway_client: Optional[GatewayStateClient] = None,
    ) -> None:
        self.factory_service = factory_service
        self.sensor_service = sensor_service
        self.incident_service = incident_service
        self.knowledge_service = knowledge_service
        self.gateway_client = gateway_client

    def execute(self, db: Session, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        # Phase 5 Gateway-backed live read-only tools (prefer live Gateway when configured)
        gw = self.gateway_client
        if name == "get_factory_summary":
            return gw.get_state("/internal/v1/state/factory-summary") if (gw and gw.is_configured) else self.factory_service.get_factory_summary(db)
        if name == "get_active_alerts":
            return gw.get_state("/internal/v1/state/alerts", {"limit": int(arguments.get("limit", 25))}) if (gw and gw.is_configured) else {"available": False, "reason": "gateway_not_configured", "alerts": []}
        if name == "get_sensor_readings":
            zone = arguments.get("zone") or arguments.get("zone_filter")
            return gw.get_state("/internal/v1/state/sensors", {"zone": zone} if zone else None) if (gw and gw.is_configured) else self.sensor_service.get_sensors_summary(db, zone_filter=zone)
        if name == "get_fire_risk":
            loc = arguments.get("location_id")
            return gw.get_state("/internal/v1/state/fire-risk", {"location_id": loc} if loc else None) if (gw and gw.is_configured) else {"available": False, "reason": "gateway_not_configured", "assessments": [], "detections": []}
        if name == "get_camera_status":
            return gw.get_state("/internal/v1/state/cameras") if (gw and gw.is_configured) else {"available": False, "reason": "gateway_not_configured", "cameras": []}
        if name == "get_worker_occupancy":
            rq = str(arguments.get("room_query", ""))
            return gw.get_state("/internal/v1/state/zones/occupancy", {"room_query": rq} if rq else None) if (gw and gw.is_configured) else self.factory_service.get_zone_occupancy(db, rq)
        if name == "get_zone_violations":
            return gw.get_state("/internal/v1/state/zones/violations", {"limit": int(arguments.get("limit", 25))}) if (gw and gw.is_configured) else {"available": False, "reason": "gateway_not_configured", "violations": []}
        if name == "get_latest_incidents":
            return gw.get_state("/internal/v1/state/incidents", {"limit": int(arguments.get("limit", 25))}) if (gw and gw.is_configured) else self.incident_service.get_incidents(db, limit=10)
        if name == "get_blueprint_information":
            return gw.get_state("/internal/v1/state/blueprints/latest") if (gw and gw.is_configured) else {"available": False, "reason": "gateway_not_configured", "blueprint": None}
        if name == "get_machinery_status":
            return gw.get_state("/internal/v1/state/machinery", {"limit": int(arguments.get("limit", 25))}) if (gw and gw.is_configured) else {"available": False, "reason": "gateway_not_configured", "observations": []}
        if name == "get_historical_events":
            return gw.get_state("/internal/v1/state/history", {"hours": int(arguments.get("hours", 24)), "limit": int(arguments.get("limit", 50))}) if (gw and gw.is_configured) else {"available": False, "reason": "gateway_not_configured", "events": []}
        if name in ("search_safety_knowledge", "search_safety_knowledge_base"):
            hits = self.knowledge_service.search_knowledge(
                query=str(arguments.get("query", "")),
                top_k=int(arguments.get("top_k", 5)),
                category=arguments.get("category"),
            )
            return {"results": hits}

        # Existing legacy tool names preserved for 100% backward compatibility
        if name == "get_factory_safety_summary":
            if gw and gw.is_configured:
                live = gw.get_state("/internal/v1/state/factory-summary")
                if live.get("available"):
                    return live
            return self.factory_service.get_factory_summary(db)
        if name == "get_zone_occupancy":
            rq = str(arguments.get("room_query", ""))
            if gw and gw.is_configured:
                live = gw.get_state("/internal/v1/state/zones/occupancy", {"room_query": rq})
                if live.get("available"):
                    return live
            return self.factory_service.get_zone_occupancy(db, rq)
        if name == "get_recent_incidents":
            return self.incident_service.get_incidents(
                db,
                severity=arguments.get("severity"),
                limit=10,
            )
        if name == "get_sensor_telemetry_and_specs":
            return self.sensor_service.get_sensors_summary(db, zone_filter=arguments.get("zone_filter"))
        if name == "get_emergency_procedures":
            return {
                "procedures": self.factory_service.get_emergency_procedures(
                    db, topic_query=arguments.get("topic_query")
                )
            }
        return {"error": f"Unknown or unauthorized tool: {name}"}

    @staticmethod
    def to_json(data: Dict[str, Any]) -> str:
        return json.dumps(data, ensure_ascii=False, default=str)[:9000]
