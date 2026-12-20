"""Relational ORM schemas for AGNI-OPERATOR operational and conversation data."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Factory(Base):
    __tablename__ = "factories"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    industry: Mapped[str] = mapped_column(String(150), nullable=False)
    location: Mapped[str] = mapped_column(String(200), nullable=False)
    safety_status: Mapped[str] = mapped_column(String(64), default="caution")
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)
    data_origin: Mapped[str] = mapped_column(String(64), default="synthetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Building(Base):
    __tablename__ = "buildings"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    factory_id: Mapped[str] = mapped_column(ForeignKey("factories.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    building_type: Mapped[str] = mapped_column(String(100), nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class Floor(Base):
    __tablename__ = "floors"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    building_id: Mapped[str] = mapped_column(ForeignKey("buildings.id"), nullable=False)
    level_number: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class RoomZone(Base):
    __tablename__ = "rooms_zones"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    floor_id: Mapped[str] = mapped_column(ForeignKey("floors.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    zone_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    zone_type: Mapped[str] = mapped_column(String(80), nullable=False)
    restricted_access: Mapped[bool] = mapped_column(Boolean, default=False)
    clearance_required: Mapped[str] = mapped_column(String(80), default="STANDARD")
    max_occupancy: Mapped[int] = mapped_column(Integer, default=10)
    current_occupancy: Mapped[int] = mapped_column(Integer, default=0)
    occupancy_confidence: Mapped[float] = mapped_column(Float, default=1.0)
    coverage_note: Mapped[str] = mapped_column(Text, default="Full sensor and camera coverage")
    risk_level: Mapped[str] = mapped_column(String(32), default="low")
    hazmat_present: Mapped[bool] = mapped_column(Boolean, default=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)
    data_origin: Mapped[str] = mapped_column(String(64), default="synthetic")


class Sensor(Base):
    __tablename__ = "sensors"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    zone_id: Mapped[str] = mapped_column(ForeignKey("rooms_zones.id"), nullable=False)
    sensor_type: Mapped[str] = mapped_column(String(80), nullable=False)
    model_reference: Mapped[str] = mapped_column(String(150), nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    normal_min: Mapped[float] = mapped_column(Float, nullable=False)
    normal_max: Mapped[float] = mapped_column(Float, nullable=False)
    critical_threshold: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="online")
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)
    data_origin: Mapped[str] = mapped_column(String(64), default="synthetic")


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sensor_id: Mapped[str] = mapped_column(ForeignKey("sensors.id"), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    is_anomaly: Mapped[bool] = mapped_column(Boolean, default=False)
    severity: Mapped[str] = mapped_column(String(32), default="normal")
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)
    data_origin: Mapped[str] = mapped_column(String(64), default="synthetic")


class Camera(Base):
    __tablename__ = "cameras"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    zone_id: Mapped[str] = mapped_column(ForeignKey("rooms_zones.id"), nullable=False)
    label: Mapped[str] = mapped_column(String(150), nullable=False)
    coverage_status: Mapped[str] = mapped_column(String(64), default="full")
    tracking_confidence: Mapped[float] = mapped_column(Float, default=0.95)
    online: Mapped[bool] = mapped_column(Boolean, default=True)
    note: Mapped[str] = mapped_column(Text, default="")
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class Worker(Base):
    __tablename__ = "workers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    employee_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    role: Mapped[str] = mapped_column(String(100), nullable=False)
    clearance_level: Mapped[str] = mapped_column(String(64), nullable=False)
    ppe_certified: Mapped[bool] = mapped_column(Boolean, default=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class AccessRecord(Base):
    __tablename__ = "access_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    worker_id: Mapped[str] = mapped_column(ForeignKey("workers.id"), nullable=False)
    zone_id: Mapped[str] = mapped_column(ForeignKey("rooms_zones.id"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)  # entry / exit / denied
    authorized: Mapped[bool] = mapped_column(Boolean, default=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class FirePredictionEvent(Base):
    __tablename__ = "fire_prediction_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    zone_id: Mapped[str] = mapped_column(ForeignKey("rooms_zones.id"), nullable=False)
    model_source: Mapped[str] = mapped_column(String(80), default="AGNI-PURVA-SIMULATED")
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_hazard: Mapped[str] = mapped_column(String(150), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    confirmed_fire: Mapped[bool] = mapped_column(Boolean, default=False)
    predicted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class FireDetectionEvent(Base):
    __tablename__ = "fire_detection_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    zone_id: Mapped[str] = mapped_column(ForeignKey("rooms_zones.id"), nullable=False)
    detector_source: Mapped[str] = mapped_column(String(80), default="AGNI-NETRA-SIMULATED")
    detection_type: Mapped[str] = mapped_column(String(80), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(64), default="monitoring")
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class VisionAIEvent(Base):
    __tablename__ = "vision_ai_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    camera_id: Mapped[str] = mapped_column(ForeignKey("cameras.id"), nullable=False)
    zone_id: Mapped[str] = mapped_column(ForeignKey("rooms_zones.id"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class Blueprint(Base):
    __tablename__ = "blueprints"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    factory_id: Mapped[str] = mapped_column(ForeignKey("factories.id"), nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    file_reference: Mapped[str] = mapped_column(String(300), nullable=False)
    zones_covered: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class MachineryStatus(Base):
    __tablename__ = "machinery_statuses"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    zone_id: Mapped[str] = mapped_column(ForeignKey("rooms_zones.id"), nullable=False)
    asset_name: Mapped[str] = mapped_column(String(150), nullable=False)
    operating_state: Mapped[str] = mapped_column(String(64), nullable=False)
    temperature_c: Mapped[float] = mapped_column(Float, nullable=False)
    vibration_rms: Mapped[float] = mapped_column(Float, nullable=False)
    motor_current_a: Mapped[float] = mapped_column(Float, nullable=False)
    alert_status: Mapped[str] = mapped_column(String(120), nullable=False)
    maintenance_due: Mapped[str] = mapped_column(String(64), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class IncidentRecord(Base):
    __tablename__ = "incident_records"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    zone_id: Mapped[Optional[str]] = mapped_column(ForeignKey("rooms_zones.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    incident_type: Mapped[str] = mapped_column(String(100), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False)
    location: Mapped[str] = mapped_column(String(150), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    corrective_action: Mapped[str] = mapped_column(Text, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)
    data_origin: Mapped[str] = mapped_column(String(64), default="synthetic")


class EmergencyProcedure(Base):
    __tablename__ = "emergency_procedures"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hazard_category: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    steps_json: Mapped[list] = mapped_column(JSON, nullable=False)
    escalation_role: Mapped[str] = mapped_column(String(150), nullable=False)
    source_reference: Mapped[str] = mapped_column(String(250), nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    data_origin: Mapped[str] = mapped_column(String(64), default="verified_source")


class OperatorConversation(Base):
    __tablename__ = "operator_conversations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    operator_id: Mapped[str] = mapped_column(String(80), default="operator-console")
    title: Mapped[str] = mapped_column(String(200), default="Operator Safety Session")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class OperatorMessage(Base):
    __tablename__ = "operator_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation_id: Mapped[str] = mapped_column(ForeignKey("operator_conversations.id"), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    citations_json: Mapped[list] = mapped_column(JSON, default=list)
    tool_calls_json: Mapped[list] = mapped_column(JSON, default=list)
    source_types_json: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AIGeneratedSummary(Base):
    __tablename__ = "ai_generated_summaries"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    factory_id: Mapped[str] = mapped_column(ForeignKey("factories.id"), nullable=False)
    summary_type: Mapped[str] = mapped_column(String(64), nullable=False)
    overall_status: Mapped[str] = mapped_column(String(64), nullable=False)
    summary_text: Mapped[str] = mapped_column(Text, nullable=False)
    data_origin: Mapped[str] = mapped_column(String(64), default="synthetic_backed_ai_summary")
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
