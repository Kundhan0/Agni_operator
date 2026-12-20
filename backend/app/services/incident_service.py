"""Incident analysis service combining operational incident fixtures and historical CSB reports."""

from __future__ import annotations

from typing import Any, Dict, Optional

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models.entities import IncidentRecord
from app.services.knowledge_service import KnowledgeBaseService


class IncidentAnalysisService:
    """Provides recent operational incidents and verified historical CSB incident lessons."""

    def __init__(self, knowledge_service: KnowledgeBaseService) -> None:
        self.knowledge_service = knowledge_service

    def get_incidents(
        self,
        db: Session,
        severity: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 20,
    ) -> Dict[str, Any]:
        q = db.query(IncidentRecord)
        if severity:
            q = q.filter(IncidentRecord.severity == severity.lower())
        if status:
            q = q.filter(IncidentRecord.status == status.lower())
        rows = q.order_by(desc(IncidentRecord.occurred_at)).limit(limit).all()

        operational_incidents = [
            {
                "incident_id": r.id,
                "zone_id": r.zone_id,
                "title": r.title,
                "incident_type": r.incident_type,
                "severity": r.severity,
                "status": r.status,
                "location": r.location,
                "summary": r.summary,
                "corrective_action": r.corrective_action,
                "occurred_at": r.occurred_at.isoformat(),
                "is_synthetic": r.is_synthetic,
                "data_origin": r.data_origin,
            }
            for r in rows
        ]

        historical = self.knowledge_service.get_historical_incident_knowledge().get("incidents", [])
        return {
            "total_operational_incidents": len(operational_incidents),
            "unresolved_count": sum(1 for i in operational_incidents if not i["status"].startswith("closed")),
            "data_disclaimer": "Recent plant incidents are synthetic test fixtures; historical CSB reports are verified public investigations.",
            "operational_incidents": operational_incidents,
            "historical_csb_incidents": historical,
        }
