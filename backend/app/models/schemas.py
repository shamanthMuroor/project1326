"""
Pydantic v2 schemas for API request/response models.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class VehicleStatus(str, Enum):
    OK = "ok"
    WARNING = "warning"
    CRITICAL = "critical"
    OFFLINE = "offline"


class SubSystem(str, Enum):
    ENGINE = "Engine"
    TRANSMISSION = "Transmission"
    CHASSIS = "Chassis"
    ELECTRICAL = "Electrical"
    ADAS = "ADAS"
    EMISSIONS = "Emissions"
    UNKNOWN = "Unknown"


class DTCSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# ---------------------------------------------------------------------------
# Vehicle
# ---------------------------------------------------------------------------

class VehicleSignals(BaseModel):
    """Real-time CAN bus signal values (SAE J1979 OBD-II PIDs)."""
    engine_rpm: float = Field(..., ge=0, le=8000, description="PID 0x0C — Engine RPM")
    coolant_temp_c: float = Field(..., ge=-40, le=215, description="PID 0x05 — Coolant Temperature °C")
    throttle_pct: float = Field(..., ge=0, le=100, description="PID 0x11 — Throttle Position %")
    vehicle_speed_kph: float = Field(..., ge=0, le=350, description="PID 0x0D — Vehicle Speed km/h")
    battery_voltage_v: float = Field(..., ge=9, le=16, description="Battery Voltage V")
    lambda_sensor_v: float = Field(..., ge=0, le=1.275, description="PID 0x14 — O2/Lambda Sensor V")
    intake_air_temp_c: float = Field(..., ge=-40, le=215, description="PID 0x0F — Intake Air Temp °C")
    boost_pressure_kpa: float = Field(..., ge=50, le=350, description="Boost/MAP Pressure kPa")
    engine_load_pct: float = Field(..., ge=0, le=100, description="PID 0x04 — Calculated Engine Load %")
    fuel_trim_pct: float = Field(..., ge=-100, le=100, description="PID 0x06 — Short-term Fuel Trim %")
    mass_airflow_gs: float = Field(..., ge=0, le=655.35, description="PID 0x10 — MAF g/s")
    oil_temp_c: float = Field(..., ge=-40, le=215, description="Engine Oil Temperature °C")


class TelemetryFrame(BaseModel):
    """A single telemetry snapshot broadcast over WebSocket."""
    timestamp: datetime
    vehicle_id: str
    signals: VehicleSignals
    anomaly_flags: List[str] = Field(default_factory=list,
                                      description="Signal names that triggered anomaly detection")
    anomaly_scores: Dict[str, float] = Field(default_factory=dict,
                                              description="Z-score per anomalous signal")
    health_score: int = Field(..., ge=0, le=100, description="Composite vehicle health 0-100")
    status: VehicleStatus


class VehicleProfile(BaseModel):
    """Static vehicle configuration / metadata."""
    vehicle_id: str
    vin: str
    make: str
    model: str
    year: int
    engine_code: str
    fuel_type: str
    odometer_km: float
    status: VehicleStatus = VehicleStatus.OK
    active_dtc_count: int = 0
    health_score: int = 100


# ---------------------------------------------------------------------------
# Diagnostics / DTC
# ---------------------------------------------------------------------------

class DTCCode(BaseModel):
    """ISO 14229 / SAE J2012 Diagnostic Trouble Code."""
    code: str = Field(..., pattern=r"^[PBCU][0-9A-F]{4}$",
                      description="DTC code e.g. P0300, C1234")
    description: str
    subsystem: SubSystem
    severity: DTCSeverity
    possible_causes: List[str] = Field(default_factory=list)
    recommended_actions: List[str] = Field(default_factory=list)
    is_active: bool = True
    first_seen: Optional[datetime] = None


class FaultAnalysisRequest(BaseModel):
    """Request body for AI-powered fault analysis."""
    vehicle_id: str
    dtc_codes: List[str] = Field(..., min_length=1, max_length=20)
    signal_snapshot: Optional[Dict[str, float]] = None
    include_recommendations: bool = True


class ZeroShotClassification(BaseModel):
    """Result from HuggingFace zero-shot-classification pipeline."""
    code: str
    subsystem: SubSystem
    confidence: float = Field(..., ge=0, le=1)
    all_scores: Dict[str, float] = Field(default_factory=dict)


class FaultAnalysisResult(BaseModel):
    vehicle_id: str
    dtc_codes: List[str]
    classifications: List[ZeroShotClassification]
    summary: str = Field("", description="AI-generated diagnostic summary")
    overall_severity: DTCSeverity
    estimated_repair_urgency: str
    analyzed_at: datetime


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------

class ReportRequest(BaseModel):
    vehicle_id: str
    include_telemetry_summary: bool = True
    include_dtc_analysis: bool = True
    include_recommendations: bool = True
    technician_notes: Optional[str] = None


class MaintenanceReport(BaseModel):
    report_id: str
    vehicle_id: str
    generated_at: datetime
    vehicle_profile: VehicleProfile
    active_dtcs: List[DTCCode]
    fault_analysis: Optional[FaultAnalysisResult]
    telemetry_summary: str
    recommendations: List[str]
    estimated_service_cost_eur: Optional[float] = None
    next_service_due_km: Optional[float] = None
