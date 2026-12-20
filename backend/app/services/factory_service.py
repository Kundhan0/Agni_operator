"""Factory operational status, occupancy, machinery, predictions vs detections, and procedures."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models.entities import (
    AIGeneratedSummary,
    AccessRecord,
    Blueprint,
    Camera,
    EmergencyProcedure,
    Factory,
    FireDetectionEvent,
    FirePredictionEvent,
    IncidentRecord,
    MachineryStatus,
    RoomZone,
    Sensor,
    SensorReading,
    VisionAIEvent,
)


class FactoryStatusService:
    """Aggregates structured operational state while distinguishing predictions vs confirmed detections."""

    def get_factory_summary(self, db: Session) -> Dict[str, Any]:
        factory = db.query(Factory).first()
        zones = db.query(RoomZone).all()
        machinery = db.query(MachineryStatus).all()
        predictions = db.query(FirePredictionEvent).order_by(desc(FirePredictionEvent.predicted_at)).all()
        detections = db.query(FireDetectionEvent).order_by(desc(FireDetectionEvent.detected_at)).all()
        vision_events = db.query(VisionAIEvent).order_by(desc(VisionAIEvent.detected_at)).all()
        incidents = db.query(IncidentRecord).order_by(desc(IncidentRecord.occurred_at)).all()
        blueprint = db.query(Blueprint).order_by(desc(Blueprint.updated_at)).first()
        latest_summary = db.query(AIGeneratedSummary).order_by(desc(AIGeneratedSummary.generated_at)).first()

        anomalies = (
            db.query(SensorReading, Sensor)
            .join(Sensor, Sensor.id == SensorReading.sensor_id)
            .filter(SensorReading.is_anomaly.is_(True))
            .order_by(desc(SensorReading.recorded_at))
            .all()
        )

        confirmed_fires = [d for d in detections if d.confirmed]
        active_predictions = [p for p in predictions if not p.confirmed_fire]
        high_risk_zones = [z for z in zones if z.risk_level in ("high", "critical")]
        restricted_zones = [z for z in zones if z.restricted_access]

        return {
            "factory": {
                "id": factory.id if factory else "UNAVAILABLE",
                "name": factory.name if factory else "No factory record",
                "industry": factory.industry if factory else "unknown",
                "location": factory.location if factory else "unknown",
                "safety_status": factory.safety_status if factory else "unknown",
                "is_synthetic": factory.is_synthetic if factory else True,
                "data_origin": factory.data_origin if factory else "synthetic",
            },
            "data_disclaimer": "All facility telemetry, occupancy, machinery, and prediction/detection fixtures are synthetic test data (not connected to live physical equipment).",
            "risk_overview": {
                "overall_condition": factory.safety_status.upper() if factory else "UNKNOWN",
                "confirmed_fire_count": len(confirmed_fires),
                "fire_prediction_warnings": len(active_predictions),
                "sensor_anomalies_count": len(anomalies),
                "unresolved_incidents_count": sum(1 for i in incidents if not i.status.startswith("closed")),
                "high_risk_zones": [{"zone_id": z.id, "name": z.name, "risk_level": z.risk_level} for z in high_risk_zones],
                "restricted_zones": [{"zone_id": z.id, "name": z.name, "clearance_required": z.clearance_required} for z in restricted_zones],
            },
            "zones": [
                {
                    "zone_id": z.id,
                    "name": z.name,
                    "zone_type": z.zone_type,
                    "restricted_access": z.restricted_access,
                    "clearance_required": z.clearance_required,
                    "current_occupancy": z.current_occupancy,
                    "max_occupancy": z.max_occupancy,
                    "occupancy_confidence": z.occupancy_confidence,
                    "coverage_note": z.coverage_note,
                    "risk_level": z.risk_level,
                    "hazmat_present": z.hazmat_present,
                    "is_synthetic": z.is_synthetic,
                }
                for z in zones
            ],
            "sensor_anomalies": [
                {
                    "sensor_id": s.id,
                    "zone_id": s.zone_id,
                    "sensor_type": s.sensor_type,
                    "value": r.value,
                    "unit": r.unit,
                    "severity": r.severity,
                    "normal_max": s.normal_max,
                    "critical_threshold": s.critical_threshold,
                    "recorded_at": r.recorded_at.isoformat(),
                    "is_synthetic": r.is_synthetic,
                }
                for r, s in anomalies
            ],
            "machinery": [
                {
                    "asset_id": m.id,
                    "zone_id": m.zone_id,
                    "asset_name": m.asset_name,
                    "operating_state": m.operating_state,
                    "temperature_c": m.temperature_c,
                    "vibration_rms": m.vibration_rms,
                    "motor_current_a": m.motor_current_a,
                    "alert_status": m.alert_status,
                    "maintenance_due": m.maintenance_due,
                    "is_synthetic": m.is_synthetic,
                }
                for m in machinery
            ],
            "fire_predictions_vs_detections": {
                "predictions": [
                    {
                        "id": p.id,
                        "zone_id": p.zone_id,
                        "model_source": p.model_source,
                        "risk_score": p.risk_score,
                        "predicted_hazard": p.predicted_hazard,
                        "explanation": p.explanation,
                        "confirmed_fire": p.confirmed_fire,
                        "predicted_at": p.predicted_at.isoformat(),
                        "is_synthetic": p.is_synthetic,
                    }
                    for p in predictions
                ],
                "confirmed_or_sensor_detections": [
                    {
                        "id": d.id,
                        "zone_id": d.zone_id,
                        "detector_source": d.detector_source,
                        "detection_type": d.detection_type,
                        "confidence": d.confidence,
                        "confirmed": d.confirmed,
                        "status": d.status,
                        "detected_at": d.detected_at.isoformat(),
                        "is_synthetic": d.is_synthetic,
                    }
                    for d in detections
                ],
            },
            "vision_ai_events": [
                {
                    "id": v.id,
                    "zone_id": v.zone_id,
                    "camera_id": v.camera_id,
                    "event_type": v.event_type,
                    "confidence": v.confidence,
                    "details": v.details,
                    "detected_at": v.detected_at.isoformat(),
                    "is_synthetic": v.is_synthetic,
                }
                for v in vision_events
            ],
            "latest_blueprint": {
                "id": blueprint.id,
                "version": blueprint.version,
                "title": blueprint.title,
                "file_reference": blueprint.file_reference,
                "zones_covered": blueprint.zones_covered,
                "is_synthetic": blueprint.is_synthetic,
            } if blueprint else None,
            "latest_ai_summary": latest_summary.summary_text if latest_summary else None,
        }

    def get_zone_occupancy(self, db: Session, room_query: str) -> Dict[str, Any]:
        zones = db.query(RoomZone).all()
        matched = [
            z for z in zones
            if room_query.lower() in z.name.lower() or room_query.lower() in z.zone_code.lower()
        ]
        if not matched:
            return {
                "found": False,
                "message": f"No room or zone matching '{room_query}' was found in the operational database.",
                "available_zones": [z.name for z in zones],
            }

        results: List[Dict[str, Any]] = []
        for z in matched:
            cams = db.query(Camera).filter(Camera.zone_id == z.id).all()
            recent_access = (
                db.query(AccessRecord)
                .filter(AccessRecord.zone_id == z.id)
                .order_by(desc(AccessRecord.occurred_at))
                .limit(5)
                .all()
            )
            insufficient_coverage = z.occupancy_confidence < 0.80 or any(c.coverage_status != "full" for c in cams)
            results.append({
                "zone_id": z.id,
                "name": z.name,
                "current_occupancy": z.current_occupancy,
                "max_occupancy": z.max_occupancy,
                "occupancy_confidence": z.occupancy_confidence,
                "insufficient_coverage_warning": insufficient_coverage,
                "coverage_note": z.coverage_note,
                "cameras": [
                    {
                        "camera_id": c.id,
                        "coverage_status": c.coverage_status,
                        "tracking_confidence": c.tracking_confidence,
                        "note": c.note,
                    }
                    for c in cams
                ],
                "recent_badge_events_count": len(recent_access),
                "is_synthetic": z.is_synthetic,
            })

        return {"found": True, "zones": results, "data_origin": "synthetic"}

    def get_emergency_procedures(self, db: Session, topic_query: Optional[str] = None) -> List[Dict[str, Any]]:
        procs = db.query(EmergencyProcedure).all()
        out = []
        for p in procs:
            if topic_query and topic_query.lower() not in (p.title + " " + p.hazard_category).lower():
                continue
            out.append({
                "procedure_id": p.id,
                "hazard_category": p.hazard_category,
                "title": p.title,
                "steps": p.steps_json,
                "escalation_role": p.escalation_role,
                "source_reference": p.source_reference,
                "source_url": p.source_url,
                "data_origin": p.data_origin,
            })
        return out if out else [
            {
                "procedure_id": p.id,
                "hazard_category": p.hazard_category,
                "title": p.title,
                "steps": p.steps_json,
                "escalation_role": p.escalation_role,
                "source_reference": p.source_reference,
                "source_url": p.source_url,
                "data_origin": p.data_origin,
            }
            for p in procs
        ]
