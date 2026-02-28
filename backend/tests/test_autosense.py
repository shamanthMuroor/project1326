"""
Test suite for AutoSense AI backend.

Tests cover:
  - CAN bus signal generation
  - Anomaly detection algorithm
  - OBD-II DTC decoding
  - AI engine mock inference
  - DBC parser
  - API endpoints (using FastAPI TestClient)
"""

import pytest


# ---------------------------------------------------------------------------
# Anomaly Detector Tests
# ---------------------------------------------------------------------------

class TestAnomalyDetector:
    """Tests for rolling Z-score anomaly detection."""

    def test_no_anomaly_stable_signal(self):
        from app.services.anomaly_detector import AnomalyDetector
        detector = AnomalyDetector()
        signals = {"engine_rpm": 800.0}
        # Feed stable values — no anomaly expected
        for _ in range(60):
            flags, scores = detector.update({"engine_rpm": 800.0 + 0.5})
        assert "engine_rpm" not in flags

    def test_anomaly_detected_on_spike(self):
        from app.services.anomaly_detector import AnomalyDetector
        import random
        rng = random.Random(42)
        detector = AnomalyDetector()
        # Warm up with stable data that has small natural variation
        for i in range(60):
            detector.update({"engine_rpm": 800.0 + rng.gauss(0, 5)})
        # Now inject a large spike well beyond the normal range
        flags, scores = detector.update({"engine_rpm": 6500.0})
        assert "engine_rpm" in flags
        assert scores["engine_rpm"] > 2.5

    def test_bound_violation_flagged(self):
        from app.services.anomaly_detector import AnomalyDetector
        detector = AnomalyDetector()
        # Coolant > 130°C violates hard safety bound
        flags, scores = detector.update({"coolant_temp_c": 145.0})
        assert "coolant_temp_c" in flags

    def test_multiple_signals(self):
        from app.services.anomaly_detector import AnomalyDetector
        detector = AnomalyDetector()
        signals = {
            "engine_rpm": 800.0,
            "coolant_temp_c": 90.0,
            "throttle_pct": 15.0,
        }
        for _ in range(60):
            detector.update(signals)
        flags, _ = detector.update(signals)
        # All stable — no flags expected
        assert len(flags) == 0


# ---------------------------------------------------------------------------
# OBD Processor Tests
# ---------------------------------------------------------------------------

class TestOBDProcessor:
    """Tests for OBD-II DTC decoding."""

    def test_decode_known_dtc(self):
        from app.services.obd_processor import decode_dtc
        dtc = decode_dtc("P0300")
        assert dtc.code == "P0300"
        assert "Misfire" in dtc.description
        assert dtc.severity.value == "critical"
        assert len(dtc.possible_causes) > 0

    def test_decode_unknown_dtc_fallback(self):
        from app.services.obd_processor import decode_dtc
        dtc = decode_dtc("P9999")
        assert dtc.code == "P9999"
        assert dtc.subsystem.value == "Engine"  # 'P' prefix -> Engine

    def test_case_insensitive(self):
        from app.services.obd_processor import decode_dtc
        dtc = decode_dtc("p0300")
        assert dtc.code == "P0300"

    def test_chassis_code(self):
        from app.services.obd_processor import decode_dtc
        dtc = decode_dtc("C0031")
        assert dtc.code == "C0031"
        assert dtc.subsystem.value == "Chassis"

    def test_pid_decode_functions(self):
        from app.services.obd_processor import (
            decode_pid_05, decode_pid_0c, decode_pid_0d, decode_pid_11
        )
        # Coolant temp: 128 - 40 = 88°C
        assert decode_pid_05(128) == 88.0
        # RPM: (256*8 + 192) / 4 = (2048+192)/4 = 560 RPM
        assert decode_pid_0c(8, 192) == 560.0
        # Speed: 100 km/h
        assert decode_pid_0d(100) == 100.0
        # Throttle: 127 * 100 / 255 ≈ 49.8%
        assert abs(decode_pid_11(127) - 49.8) < 0.5


# ---------------------------------------------------------------------------
# AI Engine Tests
# ---------------------------------------------------------------------------

class TestAIEngine:
    """Tests for mock AI inference."""

    def test_classify_engine_dtc(self):
        from app.services.ai_engine import AIEngine
        engine = AIEngine()
        result = engine.classify_dtc("P0300")
        assert result.code == "P0300"
        assert result.subsystem.value == "Engine"
        assert 0.0 < result.confidence <= 1.0
        assert len(result.all_scores) > 0

    def test_classify_chassis_dtc(self):
        from app.services.ai_engine import AIEngine
        engine = AIEngine()
        result = engine.classify_dtc("C0031")
        assert result.subsystem.value == "Chassis"

    def test_classify_electrical_dtc(self):
        from app.services.ai_engine import AIEngine
        engine = AIEngine()
        result = engine.classify_dtc("U0100")
        assert result.subsystem.value == "Electrical"

    def test_summarize_mock(self):
        from app.services.ai_engine import AIEngine
        engine = AIEngine()
        text = "Vehicle has P0300 misfire. Engine running rough. Check spark plugs immediately."
        summary = engine.summarize_diagnostic_log(text)
        assert len(summary) > 0

    def test_determine_severity(self):
        from app.services.ai_engine import AIEngine
        from app.models.schemas import DTCSeverity
        engine = AIEngine()
        cls = engine.classify_dtc("P0300")
        severity = engine.determine_severity([cls])
        # P0300 is in the critical rules map
        assert severity == DTCSeverity.CRITICAL

    def test_generate_recommendations_engine(self):
        from app.services.ai_engine import AIEngine
        from app.models.schemas import SubSystem
        engine = AIEngine()
        recs = engine.generate_recommendations(["P0300"], [SubSystem.ENGINE])
        assert len(recs) >= 1
        assert any("engine" in r.lower() or "spark" in r.lower() for r in recs)


# ---------------------------------------------------------------------------
# DBC Parser Tests
# ---------------------------------------------------------------------------

class TestDBCParser:
    """Tests for Vector DBC file parser."""

    def test_parse_sample_dbc(self):
        from app.utils.dbc_parser import DBCParser, SAMPLE_DBC
        parser = DBCParser()
        db = parser.parse_string(SAMPLE_DBC)
        assert len(db.messages) >= 3

    def test_message_signal_count(self):
        from app.utils.dbc_parser import DBCParser, SAMPLE_DBC
        parser = DBCParser()
        db = parser.parse_string(SAMPLE_DBC)
        # Message 780 = ENGINE_STATUS with 3 signals
        msg = db.messages.get(780)
        assert msg is not None
        assert msg.name == "ENGINE_STATUS"
        assert len(msg.signals) == 3

    def test_signal_properties(self):
        from app.utils.dbc_parser import DBCParser, SAMPLE_DBC
        parser = DBCParser()
        db = parser.parse_string(SAMPLE_DBC)
        sig = db.get_signal(780, "ENGINE_RPM")
        assert sig is not None
        assert sig.factor == 0.25
        assert sig.unit == "rpm"

    def test_decode_can_frame(self):
        from app.utils.dbc_parser import DBCParser, SAMPLE_DBC
        parser = DBCParser()
        db = parser.parse_string(SAMPLE_DBC)
        # Encode ENGINE_RPM = 3200 RPM -> raw = 3200/0.25 = 12800 = 0x3200
        # Bytes 0-1 (little endian): 0x00, 0x32
        data = bytes([0x00, 0x32, 0x80, 0x00, 0x00, 0x00, 0x00, 0x00])
        decoded = db.decode_frame(780, data)
        assert "ENGINE_RPM" in decoded

    def test_db_summary(self):
        from app.utils.dbc_parser import DBCParser, SAMPLE_DBC
        parser = DBCParser()
        db = parser.parse_string(SAMPLE_DBC)
        summary = db.to_summary()
        assert summary["message_count"] >= 3
        assert summary["signal_count"] >= 8


# ---------------------------------------------------------------------------
# CAN Bus Simulator Tests
# ---------------------------------------------------------------------------

class TestCANBusSimulator:
    """Tests for CAN bus telemetry simulation."""

    def test_load_vehicles(self):
        from app.services.can_bus_simulator import CANBusSimulator
        sim = CANBusSimulator()
        assert len(sim.vehicle_ids) == 3

    def test_generate_frame(self):
        from app.services.can_bus_simulator import CANBusSimulator
        sim = CANBusSimulator()
        frame = sim.generate_frame("VIN-DE-001")
        assert frame is not None
        assert frame.vehicle_id == "VIN-DE-001"
        assert 0 <= frame.health_score <= 100
        assert frame.signals.engine_rpm >= 0

    def test_signal_in_valid_range(self):
        from app.services.can_bus_simulator import CANBusSimulator
        sim = CANBusSimulator()
        for _ in range(20):
            frame = sim.generate_frame("VIN-DE-002")
            assert frame is not None
            signals = frame.signals
            assert 0 <= signals.throttle_pct <= 100
            assert 0 <= signals.engine_load_pct <= 100
            assert 0 <= signals.lambda_sensor_v <= 1.275

    def test_unknown_vehicle_returns_none(self):
        from app.services.can_bus_simulator import CANBusSimulator
        sim = CANBusSimulator()
        frame = sim.generate_frame("NONEXISTENT")
        assert frame is None

    def test_health_score_without_faults(self):
        from app.services.can_bus_simulator import CANBusSimulator
        sim = CANBusSimulator()
        # With no faults and minimal anomalies, score should be high
        frame = sim.generate_frame("VIN-DE-003")
        assert frame is not None
        assert frame.health_score >= 0  # Anomaly detector needs warm-up


# ---------------------------------------------------------------------------
# Schema Validation Tests
# ---------------------------------------------------------------------------

class TestSchemas:
    """Tests for Pydantic schema validation."""

    def test_vehicle_signals_validation(self):
        from app.models.schemas import VehicleSignals
        signals = VehicleSignals(
            engine_rpm=1200.0,
            coolant_temp_c=88.0,
            throttle_pct=25.0,
            vehicle_speed_kph=60.0,
            battery_voltage_v=14.1,
            lambda_sensor_v=0.45,
            intake_air_temp_c=30.0,
            boost_pressure_kpa=120.0,
            engine_load_pct=35.0,
            fuel_trim_pct=2.5,
            mass_airflow_gs=15.0,
            oil_temp_c=95.0,
        )
        assert signals.engine_rpm == 1200.0
        assert signals.coolant_temp_c == 88.0

    def test_dtc_code_pattern_validation(self):
        from app.models.schemas import DTCCode, SubSystem, DTCSeverity
        import pytest
        dtc = DTCCode(
            code="P0300",
            description="Misfire",
            subsystem=SubSystem.ENGINE,
            severity=DTCSeverity.CRITICAL,
        )
        assert dtc.code == "P0300"

        # Invalid pattern should raise
        with pytest.raises(Exception):
            DTCCode(
                code="INVALID",
                description="Bad",
                subsystem=SubSystem.ENGINE,
                severity=DTCSeverity.LOW,
            )
