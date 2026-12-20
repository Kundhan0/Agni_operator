"""Tool schemas and safe read-only tool executor for AGNI-OPERATOR."""

from __future__ import annotations

import json
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.services.factory_service import FactoryStatusService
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
]


class OperatorToolExecutor:
    """Executes strictly read-only advisory tools against DB services and Qdrant RAG."""

    def __init__(
        self,
        factory_service: FactoryStatusService,
        sensor_service: SensorInformationService,
        incident_service: IncidentAnalysisService,
        knowledge_service: KnowledgeBaseService,
    ) -> None:
        self.factory_service = factory_service
        self.sensor_service = sensor_service
        self.incident_service = incident_service
        self.knowledge_service = knowledge_service

    def execute(self, db: Session, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        if name == "get_factory_safety_summary":
            return self.factory_service.get_factory_summary(db)
        if name == "get_zone_occupancy":
            return self.factory_service.get_zone_occupancy(db, str(arguments.get("room_query", "")))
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
        if name == "search_safety_knowledge_base":
            hits = self.knowledge_service.search_knowledge(
                query=str(arguments.get("query", "")),
                top_k=int(arguments.get("top_k", 5)),
                category=arguments.get("category"),
            )
            return {"results": hits}
        return {"error": f"Unknown or unauthorized tool: {name}"}

    @staticmethod
    def to_json(data: Dict[str, Any]) -> str:
        return json.dumps(data, ensure_ascii=False, default=str)[:9000]
