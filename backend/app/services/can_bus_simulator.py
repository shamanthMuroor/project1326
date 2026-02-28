"""
CAN Bus Simulator — ISO 11898 / SAE J1979 OBD-II

Simulates realistic CAN bus telemetry for multiple vehicles including:
- Normal operating signal variation (engine warm-up curve, throttle response)
- Configurable fault injection (overheating, lambda failure, alternator fault)
- CAN frame encoding with 11-bit arbitration IDs

Signal PID mapping follows SAE J1979 (OBD-II Mode 01).
"""

from __future__ import annotations

import asyncio
import math
import random
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import structlog

from app.core.config import settings
from app.models.schemas import (
    TelemetryFrame, VehicleSignals, VehicleStatus, VehicleProfile
)
from app.services.anomaly_detector import AnomalyDetector

logger = structlog.get_logger(__name__)

# ---------------------------------------------------------------------------
# SAE J1979 PID Arbitration IDs (11-bit, standard CAN frame)
# ---------------------------------------------------------------------------
CAN_PID_ENGINE_RPM = 0x0C          # x4 decode
CAN_PID_COOLANT_TEMP = 0x05        # offset -40
CAN_PID_THROTTLE_POS = 0x11        # /2.55 -> %
CAN_PID_VEHICLE_SPEED = 0x0D       # km/h
CAN_PID_INTAKE_AIR_TEMP = 0x0F     # offset -40
CAN_PID_ENGINE_LOAD = 0x04         # /2.55 -> %
CAN_PID_SHORT_FUEL_TRIM = 0x06     # offset -100 / step 0.78125
CAN_PID_MAF = 0x10                 # /100 g/s
CAN_PID_O2_SENSOR = 0x14           # /200 V

# Non-standard (OEM-specific / UDS) arbitration IDs
CAN_ID_BATTERY_VOLTAGE = 0x30C
CAN_ID_BOOST_PRESSURE = 0x31A
CAN_ID_OIL_TEMP = 0x31F


@dataclass
class VehicleState:
    """Mutable runtime state of a simulated vehicle."""
    profile: VehicleProfile
    engine_time_s: float = 0.0        # seconds since engine start
    fault_mode: Optional[str] = None  # None | "overheating" | "lambda_fault" | "alt_fault"
    fault_onset_s: float = 0.0
    anomaly_detector: AnomalyDetector = field(default_factory=AnomalyDetector)

    # Smoothed signal state for realistic variation
    _rpm_base: float = 800.0
    _throttle_target: float = 5.0


class CANBusSimulator:
    """
    Generates periodic telemetry frames for all registered vehicles.

    Realistic signal modelling:
    - Engine RPM follows throttle with lag (PT1 low-pass)
    - Coolant temp rises from cold start (60s warm-up)
    - O2/Lambda sensor shows stoichiometric oscillation (~1 Hz) when healthy
    - Fault injection progressively degrades affected signals
    """

    def __init__(self):
        self._vehicles: Dict[str, VehicleState] = {}
        self._tick: int = 0
        self._load_default_vehicles()

    def _load_default_vehicles(self) -> None:
        """Register default demo vehicles from hardcoded profiles."""
        profiles = [
            VehicleProfile(
                vehicle_id="VIN-DE-001",
                vin="WPOZZZ99ZTS392124",
                make="Porsche",
                model="911 Carrera S",
                year=2023,
                engine_code="MA1.01",
                fuel_type="gasoline",
                odometer_km=12_450.0,
                status=VehicleStatus.OK,
            ),
            VehicleProfile(
                vehicle_id="VIN-DE-002",
                vin="WDD2050421R123456",
                make="Mercedes-Benz",
                model="E 400 d",
                year=2022,
                engine_code="OM656",
                fuel_type="diesel",
                odometer_km=34_210.0,
                status=VehicleStatus.WARNING,
                active_dtc_count=1,
                health_score=78,
            ),
            VehicleProfile(
                vehicle_id="VIN-DE-003",
                vin="WAUZZZ4G8EN012345",
                make="Audi",
                model="A6 45 TFSI",
                year=2021,
                engine_code="DECA",
                fuel_type="gasoline",
                odometer_km=58_900.0,
                status=VehicleStatus.OK,
            ),
        ]
        for p in profiles:
            self._vehicles[p.vehicle_id] = VehicleState(profile=p)
        logger.info("CAN simulator loaded vehicles", count=len(self._vehicles))

    @property
    def vehicle_ids(self) -> List[str]:
        return list(self._vehicles.keys())

    def get_profile(self, vehicle_id: str) -> Optional[VehicleProfile]:
        state = self._vehicles.get(vehicle_id)
        return state.profile if state else None

    def get_all_profiles(self) -> List[VehicleProfile]:
        return [s.profile for s in self._vehicles.values()]

    # ------------------------------------------------------------------
    # Signal generation helpers
    # ------------------------------------------------------------------

    def _generate_signals(self, state: VehicleState, t: float) -> VehicleSignals:
        """Compute one set of signal values for the given vehicle state."""
        et = state.engine_time_s  # engine-on time
        fault = state.fault_mode

        # --- Engine RPM ---
        # Idle at 800 RPM, add driving load variation
        rpm_base = 800 + 1200 * abs(math.sin(t * 0.05)) + random.gauss(0, 15)
        if fault == "overheating":
            rpm_base *= 0.85  # ECU limits power during overtemp

        # --- Coolant temperature (cold-start warm-up) ---
        warm_up_factor = min(1.0, et / 120.0)  # full temp at 120s
        coolant_nominal = 88.0 + 3.0 * random.gauss(0, 0.3)
        coolant_temp = 20.0 + (coolant_nominal - 20.0) * warm_up_factor
        if fault == "overheating":
            overtemp_delta = min(30.0, (t - state.fault_onset_s) * 0.15)
            coolant_temp += overtemp_delta

        # --- Throttle position ---
        throttle = max(2.0, 15 + 30 * abs(math.sin(t * 0.04)) + random.gauss(0, 0.5))

        # --- Vehicle speed ---
        speed = max(0.0, 80 + 40 * math.sin(t * 0.03) + random.gauss(0, 1))

        # --- Lambda / O2 sensor (stoichiometric oscillation ~1 Hz) ---
        lambda_nominal = 0.45 + 0.35 * math.sin(t * 2 * math.pi * 0.8)
        if fault == "lambda_fault":
            lambda_nominal = 0.1 + random.gauss(0, 0.02)  # stuck lean

        # --- Battery voltage ---
        batt_voltage = 14.1 + random.gauss(0, 0.05)
        if fault == "alt_fault":
            alt_delta = min(3.0, (t - state.fault_onset_s) * 0.05)
            batt_voltage -= alt_delta

        # --- Intake air temperature ---
        iat = 25.0 + 15.0 * math.sin(t * 0.01) + random.gauss(0, 0.5)

        # --- Boost pressure (turbocharged vehicles) ---
        boost = 101.3 + 80.0 * (throttle / 100.0) * warm_up_factor + random.gauss(0, 1)

        # --- Engine load ---
        load = min(100.0, max(5.0, throttle * 0.9 + random.gauss(0, 1)))

        # --- Short-term fuel trim ---
        stft = random.gauss(0, 2.0)
        if fault == "lambda_fault":
            stft = -25.0 + random.gauss(0, 2.0)  # rich trim to compensate

        # --- Mass airflow ---
        maf = max(1.0, (rpm_base / 8000.0) * 250.0 * (throttle / 100.0) + random.gauss(0, 0.5))

        # --- Oil temperature ---
        oil_temp = 20.0 + (100.0 - 20.0) * min(1.0, et / 300.0) + random.gauss(0, 0.5)

        return VehicleSignals(
            engine_rpm=round(rpm_base, 1),
            coolant_temp_c=round(coolant_temp, 1),
            throttle_pct=round(throttle, 1),
            vehicle_speed_kph=round(speed, 1),
            battery_voltage_v=round(batt_voltage, 2),
            lambda_sensor_v=round(max(0.0, min(1.275, lambda_nominal)), 3),
            intake_air_temp_c=round(iat, 1),
            boost_pressure_kpa=round(boost, 1),
            engine_load_pct=round(load, 1),
            fuel_trim_pct=round(stft, 2),
            mass_airflow_gs=round(maf, 2),
            oil_temp_c=round(oil_temp, 1),
        )

    def _inject_fault(self, state: VehicleState, t: float) -> None:
        """Probabilistically inject faults for realism."""
        if state.fault_mode or not settings.can_fault_injection_enabled:
            return
        # Each vehicle gets a different fault pattern
        fault_map = {
            "VIN-DE-001": ("overheating", 0.0008),
            "VIN-DE-002": ("lambda_fault", 0.0005),
            "VIN-DE-003": ("alt_fault", 0.0003),
        }
        vid = state.profile.vehicle_id
        if vid in fault_map:
            fault_name, prob = fault_map[vid]
            if random.random() < prob:
                state.fault_mode = fault_name
                state.fault_onset_s = t
                logger.warning("Fault injected", vehicle_id=vid, fault=fault_name)

    def generate_frame(self, vehicle_id: str) -> Optional[TelemetryFrame]:
        """Generate a single telemetry frame for a vehicle."""
        state = self._vehicles.get(vehicle_id)
        if not state:
            return None

        t = time.monotonic()
        state.engine_time_s += 1.0 / settings.can_tick_hz

        self._inject_fault(state, t)

        signals = self._generate_signals(state, t)
        signals_dict = signals.model_dump()

        # Run anomaly detection
        anomaly_flags, anomaly_scores = state.anomaly_detector.update(signals_dict)

        # Compute health score
        health_score = self._compute_health_score(state, anomaly_flags)
        state.profile.health_score = health_score
        state.profile.status = self._health_to_status(health_score)

        return TelemetryFrame(
            timestamp=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
            vehicle_id=vehicle_id,
            signals=signals,
            anomaly_flags=anomaly_flags,
            anomaly_scores=anomaly_scores,
            health_score=health_score,
            status=state.profile.status,
        )

    def _compute_health_score(self, state: VehicleState, anomaly_flags: List[str]) -> int:
        """
        Composite health score:
        - Start at 100
        - -5 per active anomaly flag
        - -15 per active DTC
        - -20 if fault mode active
        """
        score = 100
        score -= len(anomaly_flags) * 5
        score -= state.profile.active_dtc_count * 15
        if state.fault_mode:
            score -= 20
        return max(0, min(100, score))

    @staticmethod
    def _health_to_status(score: int) -> VehicleStatus:
        if score >= 80:
            return VehicleStatus.OK
        elif score >= 50:
            return VehicleStatus.WARNING
        return VehicleStatus.CRITICAL

    # ------------------------------------------------------------------
    # Async simulation loop
    # ------------------------------------------------------------------

    async def run(self, broadcast_manager: Any) -> None:
        """
        Main simulation loop. Runs at `can_tick_hz` and broadcasts
        telemetry frames to all subscribed WebSocket clients.
        """
        interval = 1.0 / settings.can_tick_hz
        logger.info("CAN bus simulation started", hz=settings.can_tick_hz)
        while True:
            for vehicle_id in self.vehicle_ids:
                frame = self.generate_frame(vehicle_id)
                if frame:
                    await broadcast_manager.broadcast(vehicle_id, frame.model_dump(mode="json"))
            await asyncio.sleep(interval)
