"""
Diagnostics routes — DTC decoding and AI-powered fault analysis.

HuggingFace tasks used:
  - zero-shot-classification (facebook/bart-large-mnli)
  - summarization (facebook/bart-large-cnn)
"""

from datetime import datetime
from typing import List

from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    DTCCode, FaultAnalysisRequest, FaultAnalysisResult, ZeroShotClassification
)
from app.services.obd_processor import decode_dtc
from app.services.ai_engine import ai_engine

router = APIRouter()


@router.get("/dtc/{code}", response_model=DTCCode)
async def decode_fault_code(code: str):
    """
    Decode a DTC fault code (ISO 14229 / SAE J2012 format).

    Returns description, subsystem, severity, possible causes,
    and recommended actions from the local DTC database.

    Example: GET /api/v1/diagnostics/dtc/P0300
    """
    code = code.upper()
    if not _is_valid_dtc(code):
        raise HTTPException(
            status_code=422,
            detail=f"Invalid DTC format: '{code}'. Expected e.g. P0300, C1234, B0100, U0100"
        )
    return decode_dtc(code)


@router.post("/analyze", response_model=FaultAnalysisResult)
async def analyze_faults(request: FaultAnalysisRequest):
    """
    AI-powered fault analysis using HuggingFace zero-shot classification.

    - Classifies each DTC into automotive subsystem (Engine, Transmission, etc.)
    - Generates confidence scores per subsystem
    - Summarizes overall fault pattern
    - Provides maintenance recommendations

    HuggingFace task: zero-shot-classification (facebook/bart-large-mnli)
    """
    classifications: List[ZeroShotClassification] = []

    for code in request.dtc_codes:
        code = code.upper()
        if not _is_valid_dtc(code):
            continue
        cls = ai_engine.classify_dtc(code)
        classifications.append(cls)

    if not classifications:
        raise HTTPException(status_code=422, detail="No valid DTC codes provided")

    severity = ai_engine.determine_severity(classifications)
    urgency = ai_engine.urgency_label(severity)

    # Generate diagnostic summary using summarization pipeline
    log_text = _build_log_text(request, classifications)
    summary = ai_engine.summarize_diagnostic_log(log_text)

    recommendations = []
    if request.include_recommendations:
        subsystems = [c.subsystem for c in classifications]
        recommendations = ai_engine.generate_recommendations(request.dtc_codes, subsystems)

    return FaultAnalysisResult(
        vehicle_id=request.vehicle_id,
        dtc_codes=request.dtc_codes,
        classifications=classifications,
        summary=summary,
        overall_severity=severity,
        estimated_repair_urgency=urgency,
        analyzed_at=datetime.utcnow(),
    )


def _is_valid_dtc(code: str) -> bool:
    import re
    return bool(re.match(r"^[PBCU][0-9A-F]{4}$", code))


def _build_log_text(request: FaultAnalysisRequest, classifications: List[ZeroShotClassification]) -> str:
    """Build a human-readable diagnostic log for summarization."""
    lines = [f"Vehicle {request.vehicle_id} diagnostic report."]
    lines.append(f"Active fault codes: {', '.join(request.dtc_codes)}.")
    for cls in classifications:
        lines.append(
            f"Code {cls.code} classified as {cls.subsystem.value} fault "
            f"with {cls.confidence:.0%} confidence."
        )
    if request.signal_snapshot:
        lines.append("Current signal readings:")
        for k, v in request.signal_snapshot.items():
            lines.append(f"  {k}: {v}")
    return " ".join(lines)
