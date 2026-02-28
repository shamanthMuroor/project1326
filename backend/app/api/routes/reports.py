"""
Report generation routes.

Generates structured maintenance reports combining:
  - Vehicle profile data
  - Active DTC analysis (via AI engine)
  - Telemetry summary
  - AI-generated recommendations
"""

import json
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.db_models import GeneratedReport
from app.models.schemas import (
    ReportRequest, MaintenanceReport, VehicleStatus
)
from app.services.can_bus_simulator import can_simulator
from app.services.obd_processor import decode_dtc
from app.services.ai_engine import ai_engine

router = APIRouter()

# Simulated active DTCs per vehicle for demo purposes
_DEMO_DTCS = {
    "VIN-DE-001": ["P0128"],
    "VIN-DE-002": ["P0420", "P0171"],
    "VIN-DE-003": [],
}


@router.post("/generate", response_model=MaintenanceReport)
async def generate_report(
    request: ReportRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate a comprehensive maintenance report for a vehicle.

    Uses AI to:
    1. Classify all active DTCs into subsystems (zero-shot classification)
    2. Summarize the diagnostic session (summarization)
    3. Generate service recommendations (text generation)

    Returns a structured MaintenanceReport JSON suitable for integration
    with dealer management systems (DMS) or SAP S/4HANA.
    """
    profile = can_simulator.get_profile(request.vehicle_id)
    if not profile:
        raise HTTPException(status_code=404, detail=f"Vehicle '{request.vehicle_id}' not found")

    # Get active DTCs
    dtc_codes_raw = _DEMO_DTCS.get(request.vehicle_id, [])
    active_dtcs = [decode_dtc(code) for code in dtc_codes_raw]

    # AI fault analysis
    fault_analysis = None
    if dtc_codes_raw and request.include_dtc_analysis:
        from app.models.schemas import FaultAnalysisRequest
        fa_request = FaultAnalysisRequest(
            vehicle_id=request.vehicle_id,
            dtc_codes=dtc_codes_raw,
            include_recommendations=request.include_recommendations,
        )
        classifications = [ai_engine.classify_dtc(c) for c in dtc_codes_raw]
        severity = ai_engine.determine_severity(classifications)
        log_text = f"Vehicle {request.vehicle_id} with DTCs: {', '.join(dtc_codes_raw)}."
        summary_text = ai_engine.summarize_diagnostic_log(log_text)
        recommendations = ai_engine.generate_recommendations(
            dtc_codes_raw, [c.subsystem for c in classifications]
        )
        from app.models.schemas import FaultAnalysisResult
        fault_analysis = FaultAnalysisResult(
            vehicle_id=request.vehicle_id,
            dtc_codes=dtc_codes_raw,
            classifications=classifications,
            summary=summary_text,
            overall_severity=severity,
            estimated_repair_urgency=ai_engine.urgency_label(severity),
            analyzed_at=datetime.utcnow(),
        )
    else:
        recommendations = ["No active fault codes detected. Vehicle within normal parameters."]

    # Telemetry summary
    telemetry_summary = (
        f"Vehicle health score: {profile.health_score}/100. "
        f"Status: {profile.status.value}. "
        f"Odometer: {profile.odometer_km:,.0f} km. "
        f"Active DTCs: {len(active_dtcs)}."
    )
    if request.technician_notes:
        telemetry_summary += f" Technician notes: {request.technician_notes}"

    report_id = str(uuid.uuid4())
    report = MaintenanceReport(
        report_id=report_id,
        vehicle_id=request.vehicle_id,
        generated_at=datetime.utcnow(),
        vehicle_profile=profile,
        active_dtcs=active_dtcs,
        fault_analysis=fault_analysis,
        telemetry_summary=telemetry_summary,
        recommendations=recommendations,
        next_service_due_km=profile.odometer_km + 15_000,
    )

    # Persist report
    db_report = GeneratedReport(
        report_id=report_id,
        vehicle_id=request.vehicle_id,
        report_json=report.model_dump_json(),
    )
    db.add(db_report)
    await db.commit()

    return report


@router.get("/{report_id}", response_model=MaintenanceReport)
async def get_report(report_id: str, db: AsyncSession = Depends(get_db)):
    """Retrieve a previously generated report by ID."""
    from sqlalchemy import select
    result = await db.execute(
        select(GeneratedReport).where(GeneratedReport.report_id == report_id)
    )
    db_report = result.scalar_one_or_none()
    if not db_report:
        raise HTTPException(status_code=404, detail=f"Report '{report_id}' not found")
    return MaintenanceReport.model_validate_json(db_report.report_json)
