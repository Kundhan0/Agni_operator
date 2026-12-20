"""Sensor information service combining DB telemetry fixtures and verified specs."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models.entities import RoomZone, Sensor, SensorReading
from app.services.knowledge_service import KnowledgeBaseService


class SensorInformationService:
    """Retrieves sensor inventory, latest readings, anomalies, and datasheet limits."""

    def __init__(self, knowledge_service: KnowledgeBaseService) -> None:
        self.knowledge_service = knowledge_service

    def get_sensors_summary(self, db: Session, zone_filter: Optional[str] = None) -> Dict[str, Any]:
        query = db.query(Sensor)
        if zone_filter:
            query = query.filter(Sensor.zone_id.ilike(f"%{zone_filter}%"))
        sensors = query.all()
        zones = {z.id: z for z in db.query(RoomZone).all()}

        items: List[Dict[str, Any]] = []
        anomaly_count = 0

        for s in sensors:
            latest = (
                db.query(SensorReading)
                .filter(SensorReading.sensor_id == s.id)
                .order_by(desc(SensorReading.recorded_at))
                .first()
            )
            is_anom = bool(latest.is_anomaly) if latest else False
            if is_anom:
                anomaly_count += 1
            zone = zones.get(s.zone_id)
            items.append({
                "sensor_id": s.id,
                "zone_id": s.zone_id,
                "zone_name": zone.name if zone else s.zone_id,
                "sensor_type": s.sensor_type,
                "model_reference": s.model_reference,
                "unit": s.unit,
                "normal_range": f"{s.normal_min} to {s.normal_max} {s.unit}",
                "critical_threshold": f"{s.critical_threshold} {s.unit}",
                "latest_value": latest.value if latest else None,
                "severity": latest.severity if latest else "unavailable",
                "is_anomaly": is_anom,
                "recorded_at": latest.recorded_at.isoformat() if latest else None,
                "status": s.status,
                "is_synthetic": s.is_synthetic,
                "data_origin": s.data_origin,
            })

        ref_specs = self.knowledge_service.get_sensor_reference_specs().get("sensors", [])
        return {
            "total_sensors": len(items),
            "anomaly_count": anomaly_count,
            "data_disclaimer": "Operational sensor readings shown are synthetic test fixtures (is_synthetic=true), not live factory hardware.",
            "sensors": items,
            "verified_datasheet_references": ref_specs,
        }
