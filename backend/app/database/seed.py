"""Idempotent database seeding with clearly labeled synthetic fixtures + verified procedure refs."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.entities import (
    AIGeneratedSummary,
    AccessRecord,
    Blueprint,
    Building,
    Camera,
    EmergencyProcedure,
    Factory,
    FireDetectionEvent,
    FirePredictionEvent,
    Floor,
    IncidentRecord,
    MachineryStatus,
    RoomZone,
    Sensor,
    SensorReading,
    VisionAIEvent,
    Worker,
)


def seed_database(db: Session) -> None:
    if db.query(Factory).count() > 0:
        return

    now = datetime.now(timezone.utc)

    # 1. Factory, Buildings, Floors
    db.add(
        Factory(
            id="FAC-SYN-001",
            name="Agni-Map Reference Industrial Plant (Synthetic Test Facility)",
            industry="General & Chemical-Process Manufacturing",
            location="Pune Industrial Corridor (Synthetic Fixture)",
            safety_status="caution",
            is_synthetic=True,
            data_origin="synthetic",
        )
    )
    db.add_all([
        Building(id="BLD-A", factory_id="FAC-SYN-001", name="Main Production & Utilities Block", building_type="Manufacturing & Thermal", is_synthetic=True),
        Building(id="BLD-B", factory_id="FAC-SYN-001", name="Control, Server & Hazmat Wing", building_type="Operations & Storage", is_synthetic=True),
    ])
    db.add_all([
        Floor(id="FLR-A0", building_id="BLD-A", level_number=0, name="Ground Production Floor", is_synthetic=True),
        Floor(id="FLR-B0", building_id="BLD-B", level_number=0, name="Ground Hazmat & IT Wing", is_synthetic=True),
    ])

    # 2. Rooms & Zones (aligned with Section 6 example queries)
    db.add_all([
        RoomZone(
            id="ZONE-A1", floor_id="FLR-A0", zone_code="ZONE-A1",
            name="CNC Machining Bay A1", zone_type="production",
            restricted_access=False, clearance_required="L1-FLOOR",
            max_occupancy=12, current_occupancy=6, occupancy_confidence=0.96,
            coverage_note="Dual overhead cameras + badge gate active",
            risk_level="low", hazmat_present=False, is_synthetic=True, data_origin="synthetic",
        ),
        RoomZone(
            id="ZONE-A2", floor_id="FLR-A0", zone_code="ZONE-A2",
            name="Compressor & Air Utility Bay A2", zone_type="utilities",
            restricted_access=True, clearance_required="L2-MAINT",
            max_occupancy=4, current_occupancy=1, occupancy_confidence=0.92,
            coverage_note="Full camera and vibration telemetry active",
            risk_level="high", hazmat_present=False, is_synthetic=True, data_origin="synthetic",
        ),
        RoomZone(
            id="ZONE-F02", floor_id="FLR-A0", zone_code="ZONE-F02",
            name="Furnace Room 02", zone_type="thermal_process",
            restricted_access=True, clearance_required="L3-THERMAL",
            max_occupancy=4, current_occupancy=2, occupancy_confidence=0.94,
            coverage_note="IR thermal + PT100 RTD + UV/IR flame detector active",
            risk_level="high", hazmat_present=True, is_synthetic=True, data_origin="synthetic",
        ),
        RoomZone(
            id="ZONE-C2", floor_id="FLR-B0", zone_code="ZONE-C2",
            name="Solvent & Chemical Storage Room C2", zone_type="hazmat_storage",
            restricted_access=True, clearance_required="L3-HAZMAT",
            max_occupancy=3, current_occupancy=1, occupancy_confidence=0.91,
            coverage_note="Gas LEL + UV/IR flame + lone-worker timer active",
            risk_level="high", hazmat_present=True, is_synthetic=True, data_origin="synthetic",
        ),
        RoomZone(
            id="ZONE-SRV-01", floor_id="FLR-B0", zone_code="ZONE-SRV-01",
            name="Server Room", zone_type="critical_it",
            restricted_access=True, clearance_required="L4-IT-SEC",
            max_occupancy=4, current_occupancy=2, occupancy_confidence=0.58,
            coverage_note="INSUFFICIENT CAMERA COVERAGE: Server rack aisle 2 occluded; camera CAM-SRV-01 tracking confidence 0.58 (below 0.80 threshold). Verify via badge log.",
            risk_level="medium", hazmat_present=False, is_synthetic=True, data_origin="synthetic",
        ),
        RoomZone(
            id="ZONE-E1", floor_id="FLR-B0", zone_code="ZONE-E1",
            name="High-Voltage Switchgear Room E1", zone_type="electrical",
            restricted_access=True, clearance_required="L4-ELECTRICAL",
            max_occupancy=2, current_occupancy=0, occupancy_confidence=0.98,
            coverage_note="LOTO interlock + CT current + optical smoke sensor active",
            risk_level="medium", hazmat_present=False, is_synthetic=True, data_origin="synthetic",
        ),
    ])

    # 3. Sensors & Readings (tied to Phase 1 real datasheets)
    sensors = [
        Sensor(id="SEN-TEMP-F02-01", zone_id="ZONE-F02", sensor_type="Temperature (PT100 RTD)", model_reference="Stork-Tronic Pt100-2L", unit="°C", normal_min=180.0, normal_max=420.0, critical_threshold=460.0, status="online", is_synthetic=True),
        Sensor(id="SEN-FLM-F02-01", zone_id="ZONE-F02", sensor_type="Flame Detector (UV/IR)", model_reference="Fike P124301", unit="alarm_index", normal_min=0.0, normal_max=0.2, critical_threshold=0.8, status="online", is_synthetic=True),
        Sensor(id="SEN-VIB-A2-01", zone_id="ZONE-A2", sensor_type="Vibration Transmitter", model_reference="Vibrasens 425.01 (ISO 10816)", unit="mm/s RMS", normal_min=0.5, normal_max=4.5, critical_threshold=7.1, status="online", is_synthetic=True),
        Sensor(id="SEN-TEMP-A2-01", zone_id="ZONE-A2", sensor_type="Temperature (PT100 RTD)", model_reference="Stork-Tronic Pt100-2L", unit="°C", normal_min=35.0, normal_max=75.0, critical_threshold=85.0, status="online", is_synthetic=True),
        Sensor(id="SEN-GAS-C2-01", zone_id="ZONE-C2", sensor_type="Combustible Gas Sensor", model_reference="Hanwei MQ-2", unit="% LEL", normal_min=0.0, normal_max=10.0, critical_threshold=20.0, status="online", is_synthetic=True),
        Sensor(id="SEN-SMK-SRV-01", zone_id="ZONE-SRV-01", sensor_type="Photoelectric Smoke Detector", model_reference="Ravel RE-316S-2L", unit="% obs/m", normal_min=0.0, normal_max=1.5, critical_threshold=3.0, status="online", is_synthetic=True),
        Sensor(id="SEN-HUM-SRV-01", zone_id="ZONE-SRV-01", sensor_type="Humidity & Temperature", model_reference="Sensirion SHT3x-DIS", unit="%RH", normal_min=35.0, normal_max=60.0, critical_threshold=75.0, status="online", is_synthetic=True),
        Sensor(id="SEN-CUR-E1-01", zone_id="ZONE-E1", sensor_type="Current Transformer", model_reference="YHDC SCT-013-000", unit="A", normal_min=0.0, normal_max=80.0, critical_threshold=95.0, status="online", is_synthetic=True),
        Sensor(id="SEN-PRS-F02-01", zone_id="ZONE-F02", sensor_type="Pressure Transmitter", model_reference="WIKA Model S-20", unit="bar", normal_min=1.0, normal_max=12.0, critical_threshold=15.0, status="online", is_synthetic=True),
    ]
    db.add_all(sensors)

    readings = [
        SensorReading(sensor_id="SEN-TEMP-F02-01", value=448.5, unit="°C", is_anomaly=True, severity="warning", recorded_at=now - timedelta(minutes=3), is_synthetic=True),
        SensorReading(sensor_id="SEN-FLM-F02-01", value=0.12, unit="alarm_index", is_anomaly=False, severity="normal", recorded_at=now - timedelta(minutes=2), is_synthetic=True),
        SensorReading(sensor_id="SEN-VIB-A2-01", value=6.8, unit="mm/s RMS", is_anomaly=True, severity="warning", recorded_at=now - timedelta(minutes=4), is_synthetic=True),
        SensorReading(sensor_id="SEN-TEMP-A2-01", value=88.4, unit="°C", is_anomaly=True, severity="critical", recorded_at=now - timedelta(minutes=4), is_synthetic=True),
        SensorReading(sensor_id="SEN-GAS-C2-01", value=4.2, unit="% LEL", is_anomaly=False, severity="normal", recorded_at=now - timedelta(minutes=5), is_synthetic=True),
        SensorReading(sensor_id="SEN-SMK-SRV-01", value=0.25, unit="% obs/m", is_anomaly=False, severity="normal", recorded_at=now - timedelta(minutes=2), is_synthetic=True),
        SensorReading(sensor_id="SEN-HUM-SRV-01", value=46.8, unit="%RH", is_anomaly=False, severity="normal", recorded_at=now - timedelta(minutes=2), is_synthetic=True),
        SensorReading(sensor_id="SEN-CUR-E1-01", value=42.0, unit="A", is_anomaly=False, severity="normal", recorded_at=now - timedelta(minutes=6), is_synthetic=True),
        SensorReading(sensor_id="SEN-PRS-F02-01", value=9.8, unit="bar", is_anomaly=False, severity="normal", recorded_at=now - timedelta(minutes=3), is_synthetic=True),
    ]
    db.add_all(readings)

    # 4. Cameras
    db.add_all([
        Camera(id="CAM-A1-01", zone_id="ZONE-A1", label="CNC Bay North Overhead", coverage_status="full", tracking_confidence=0.96, online=True, note="Clear line of sight", is_synthetic=True),
        Camera(id="CAM-F02-01", zone_id="ZONE-F02", label="Furnace Room 02 Thermal/Optical", coverage_status="full", tracking_confidence=0.94, online=True, note="Monitoring furnace front", is_synthetic=True),
        Camera(id="CAM-SRV-01", zone_id="ZONE-SRV-01", label="Server Room Entry Ceiling Cam", coverage_status="partial", tracking_confidence=0.58, online=True, note="Rear rack aisle occluded; confidence below 0.80 threshold", is_synthetic=True),
        Camera(id="CAM-C2-01", zone_id="ZONE-C2", label="Solvent Storage Door Cam", coverage_status="full", tracking_confidence=0.91, online=True, note="Monitoring drum aisle and EXIT-S2", is_synthetic=True),
    ])

    # 5. Workers & Access Records
    db.add_all([
        Worker(id="WRK-101", employee_code="EMP-SYN-101", role="IT Infrastructure Engineer", clearance_level="L4-IT-SEC", ppe_certified=True, is_synthetic=True),
        Worker(id="WRK-102", employee_code="EMP-SYN-102", role="Network Safety Auditor", clearance_level="L4-IT-SEC", ppe_certified=True, is_synthetic=True),
        Worker(id="WRK-103", employee_code="EMP-SYN-103", role="Hazmat Storekeeper", clearance_level="L3-HAZMAT", ppe_certified=True, is_synthetic=True),
        Worker(id="WRK-104", employee_code="EMP-SYN-104", role="Thermal Process Operator", clearance_level="L3-THERMAL", ppe_certified=True, is_synthetic=True),
    ])
    db.add_all([
        AccessRecord(worker_id="WRK-101", zone_id="ZONE-SRV-01", event_type="entry", authorized=True, occurred_at=now - timedelta(minutes=38), is_synthetic=True),
        AccessRecord(worker_id="WRK-102", zone_id="ZONE-SRV-01", event_type="entry", authorized=True, occurred_at=now - timedelta(minutes=21), is_synthetic=True),
        AccessRecord(worker_id="WRK-103", zone_id="ZONE-C2", event_type="entry", authorized=True, occurred_at=now - timedelta(minutes=14), is_synthetic=True),
        AccessRecord(worker_id="WRK-104", zone_id="ZONE-F02", event_type="entry", authorized=True, occurred_at=now - timedelta(minutes=55), is_synthetic=True),
    ])

    # 6. Fire Predictions vs Confirmed Fire Detections + Vision AI Events
    db.add(
        FirePredictionEvent(
            id="PRED-SYN-001",
            zone_id="ZONE-F02",
            model_source="AGNI-PURVA-SIMULATED",
            risk_score=0.74,
            predicted_hazard="Elevated thermal drift in Furnace Room 02 (not yet a confirmed fire)",
            explanation="PT100 temperature trend rose +28.5 C above normal max (448.5 C vs 420 C ceiling).",
            confirmed_fire=False,
            predicted_at=now - timedelta(minutes=3),
            is_synthetic=True,
        )
    )
    db.add(
        FireDetectionEvent(
            id="FDET-SYN-001",
            zone_id="ZONE-F02",
            detector_source="AGNI-NETRA-SIMULATED",
            detection_type="no_open_flame_confirmed",
            confidence=0.12,
            confirmed=False,
            status="monitoring_no_confirmed_fire",
            detected_at=now - timedelta(minutes=2),
            is_synthetic=True,
        )
    )
    db.add_all([
        VisionAIEvent(
            id="VIS-SYN-001",
            camera_id="CAM-C2-01",
            zone_id="ZONE-C2",
            event_type="egress_partial_obstruction",
            confidence=0.87,
            details="Pallet detected partially obstructing South Chemical Wing exit EXIT-S2.",
            detected_at=now - timedelta(minutes=18),
            is_synthetic=True,
        ),
        VisionAIEvent(
            id="VIS-SYN-002",
            camera_id="CAM-SRV-01",
            zone_id="ZONE-SRV-01",
            event_type="low_confidence_occupancy_tracking",
            confidence=0.58,
            details="Server rack occlusion limits visual headcount reliability in Server Room.",
            detected_at=now - timedelta(minutes=10),
            is_synthetic=True,
        ),
    ])

    # 7. Blueprints & Machinery Status
    db.add(
        Blueprint(
            id="BP-SYN-001",
            factory_id="FAC-SYN-001",
            version="v3.2-2026-11",
            title="Agni-Map Reference Plant Ground Floor Safety & Egress Blueprint (Synthetic)",
            file_reference="synthetic://agni-map/blueprints/FAC-SYN-001/v3.2",
            zones_covered="ZONE-A1, ZONE-A2, ZONE-F02, ZONE-C2, ZONE-SRV-01, ZONE-E1",
            updated_at=now - timedelta(days=12),
            is_synthetic=True,
        )
    )
    db.add_all([
        MachineryStatus(
            id="MCH-COMP-04", zone_id="ZONE-A2", asset_name="Rotary Screw Air Compressor #4",
            operating_state="running_abnormal", temperature_c=88.4, vibration_rms=6.8,
            motor_current_a=47.2, alert_status="WARNING_HIGH_VIBRATION_AND_BEARING_TEMP",
            maintenance_due="IMMEDIATE_LOTO_INSPECTION", updated_at=now - timedelta(minutes=4), is_synthetic=True,
        ),
        MachineryStatus(
            id="MCH-FURN-02", zone_id="ZONE-F02", asset_name="Heat-Treatment Furnace #02",
            operating_state="running_elevated_temp", temperature_c=448.5, vibration_rms=1.9,
            motor_current_a=64.0, alert_status="CAUTION_TEMPERATURE_ABOVE_NORMAL_MAX",
            maintenance_due="THERMAL_CHECK_REQUIRED", updated_at=now - timedelta(minutes=3), is_synthetic=True,
        ),
        MachineryStatus(
            id="MCH-CNC-02", zone_id="ZONE-A1", asset_name="5-Axis CNC Milling Center #2",
            operating_state="running_normal", temperature_c=46.1, vibration_rms=1.4,
            motor_current_a=18.5, alert_status="NORMAL",
            maintenance_due="2027-01-10", updated_at=now - timedelta(minutes=5), is_synthetic=True,
        ),
    ])

    # 8. Incident Records (Synthetic live/recent + Historical CSB summary reference)
    db.add_all([
        IncidentRecord(
            id="INC-SYN-24H-01",
            zone_id="ZONE-A2",
            title="Compressor #4 Bearing Temperature & Vibration Spike",
            incident_type="machinery_thermal_vibration_anomaly",
            severity="high",
            status="open_inspection_scheduled",
            location="Compressor & Air Utility Bay A2 (ZONE-A2)",
            summary="Bearing temperature reached 88.4 C (above 85 C critical threshold) with 6.8 mm/s RMS vibration (ISO 10816 Zone C).",
            corrective_action="Schedule LOTO energy isolation per OSHA 3120 and inspect drive-end bearing and lubrication.",
            occurred_at=now - timedelta(hours=4),
            is_synthetic=True,
            data_origin="synthetic",
        ),
        IncidentRecord(
            id="INC-SYN-24H-02",
            zone_id="ZONE-C2",
            title="Partial Obstruction Detected at Fire Exit EXIT-S2",
            incident_type="egress_obstruction_near_miss",
            severity="medium",
            status="open_clearance_required",
            location="Solvent & Chemical Storage Room C2 (ZONE-C2)",
            summary="Vision AI flagged a storage pallet partially blocking South Chemical Wing fire exit path.",
            corrective_action="Dispatch floor supervisor to immediately clear egress route per OSHA 3088 and Model Factories Rules.",
            occurred_at=now - timedelta(minutes=18),
            is_synthetic=True,
            data_origin="synthetic",
        ),
        IncidentRecord(
            id="INC-SYN-24H-03",
            zone_id="ZONE-F02",
            title="Furnace Room 02 Thermal Drift Warning",
            incident_type="process_temperature_excursion",
            severity="high",
            status="monitoring_escalated",
            location="Furnace Room 02 (ZONE-F02)",
            summary="Furnace #02 RTD temperature reached 448.5 C (normal max 420 C, critical 460 C). No confirmed flame event.",
            corrective_action="Verify burner fuel/air damper, confirm cooling jacket flow, and alert Shift Thermal Supervisor.",
            occurred_at=now - timedelta(minutes=3),
            is_synthetic=True,
            data_origin="synthetic",
        ),
    ])

    # 9. Verified Emergency Procedures (from Phase 1 OSHA / NDMA sources)
    db.add_all([
        EmergencyProcedure(
            id="PROC-THERMAL-001",
            hazard_category="abnormal_furnace_temperature",
            title="Abnormal Furnace / Thermal Equipment Temperature Excursion Procedure",
            steps_json=[
                "Verify reading across independent sensors (PT100 RTD and IR/UV flame detector) to confirm thermal drift vs sensor fault.",
                "Alert the Shift Supervisor and Plant Safety Officer immediately; restrict non-essential entry to Furnace Room 02.",
                "Authorize certified thermal operator to inspect cooling water flow, fuel-air ratio, and burner interlocks via approved hardware controller.",
                "If temperature approaches critical threshold (460 C) or flame/smoke is confirmed, initiate manual/authorized Emergency Shutdown (ESD) and evacuate to Assembly Point AP-NORTH-GATE.",
                "Before any maintenance opening or inspection, apply Lockout/Tagout (LOTO) and verify zero stored thermal/pressure energy."
            ],
            escalation_role="Shift Thermal Supervisor & Plant EHS Officer",
            source_reference="OSHA 3088 (Workplace Emergencies), OSHA 3120 (LOTO), & NDMA Chemical Disasters Guidelines",
            source_url="https://www.osha.gov/sites/default/files/publications/OSHA3088.pdf",
            is_synthetic=False,
            data_origin="verified_source",
        ),
        EmergencyProcedure(
            id="PROC-FIRE-001",
            hazard_category="chemical_electrical_fire",
            title="Industrial Fire & Hazmat Evacuation Procedure",
            steps_json=[
                "Activate nearest manual fire alarm call point upon confirmed smoke or flame detection.",
                "Do not enter unventilated solvent/hazmat rooms without SCBA and gas monitoring.",
                "Use Class B/C or CO2 extinguishers only for incipient electrical/solvent fires if trained and escape path is clear.",
                "Evacuate via unobstructed fire exits (EXIT-N1 / EXIT-S2) to designated assembly points and conduct worker roll-call."
            ],
            escalation_role="Plant Fire Marshal & Emergency Coordinator",
            source_reference="NDMA Guidelines on Chemical Disasters & OSHA 3122",
            source_url="http://nidm.gov.in/pdf/guidelines/new/chemicaldisaster.pdf",
            is_synthetic=False,
            data_origin="verified_source",
        ),
    ])

    # 10. Initial AI-Generated Summary
    db.add(
        AIGeneratedSummary(
            id="SUM-SYN-001",
            factory_id="FAC-SYN-001",
            summary_type="shift_safety_overview",
            overall_status="CAUTION",
            summary_text=(
                "Synthetic Fixture Summary: 2 high-severity active alerts (Compressor #4 bearing temp 88.4 C / vibration 6.8 mm/s in ZONE-A2; "
                "Furnace Room 02 elevated temp 448.5 C with fire prediction risk score 0.74 but NO confirmed fire detection). "
                "1 medium alert (EXIT-S2 partial pallet obstruction in ZONE-C2). Server Room camera tracking confidence is low (0.58)."
            ),
            data_origin="synthetic_backed_ai_summary",
            generated_at=now,
        )
    )

    db.commit()
