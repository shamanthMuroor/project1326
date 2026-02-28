"""
HuggingFace AI Engine

Provides AI-powered diagnostics using HuggingFace Transformers pipelines:

1. Zero-Shot Classification  (facebook/bart-large-mnli)
   → Classifies DTC fault codes into automotive subsystems without fine-tuning

2. Summarization             (facebook/bart-large-cnn)
   → Condenses multi-signal diagnostic logs into technician briefs

3. Text Generation           (mock or microsoft/phi-2)
   → Generates maintenance action plans and service recommendations

The `hf_use_mock=True` setting (default) uses deterministic rule-based
stubs so the application works without GPU/download in CI/demo environments.
Set HF_USE_MOCK=false in .env to enable real model inference.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Dict, List, Optional

import structlog

from app.core.config import settings
from app.models.schemas import (
    SubSystem, DTCSeverity, ZeroShotClassification, FaultAnalysisResult
)

logger = structlog.get_logger(__name__)

# Subsystem candidate labels for zero-shot classification
SUBSYSTEM_LABELS = [s.value for s in SubSystem if s != SubSystem.UNKNOWN]

# ---------------------------------------------------------------------------
# DTC reference data
# ---------------------------------------------------------------------------

def _load_dtc_db() -> Dict[str, dict]:
    dtc_path = Path("/app/data/dtc_codes.json")
    if not dtc_path.exists():
        # Dev fallback
        dtc_path = Path(__file__).parent.parent.parent.parent / "data" / "dtc_codes.json"
    if dtc_path.exists():
        with open(dtc_path, encoding="utf-8") as f:
            return {entry["code"]: entry for entry in json.load(f)}
    return {}


_DTC_DB: Optional[Dict[str, dict]] = None


def get_dtc_db() -> Dict[str, dict]:
    global _DTC_DB
    if _DTC_DB is None:
        _DTC_DB = _load_dtc_db()
    return _DTC_DB


# ---------------------------------------------------------------------------
# Mock inference (deterministic, no model download)
# ---------------------------------------------------------------------------

# Rule-based subsystem mapping from DTC prefix + range
_DTC_SUBSYSTEM_RULES: Dict[str, SubSystem] = {
    "P0": SubSystem.ENGINE,
    "P1": SubSystem.ENGINE,
    "P2": SubSystem.EMISSIONS,
    "P3": SubSystem.ENGINE,
    "P7": SubSystem.TRANSMISSION,
    "P8": SubSystem.TRANSMISSION,
    "C0": SubSystem.CHASSIS,
    "C1": SubSystem.CHASSIS,
    "B0": SubSystem.ELECTRICAL,
    "B1": SubSystem.ELECTRICAL,
    "U0": SubSystem.ELECTRICAL,
    "U1": SubSystem.ELECTRICAL,
}

_DTC_SEVERITY_RULES: Dict[str, DTCSeverity] = {
    "P0300": DTCSeverity.CRITICAL,   # Random misfire
    "P0420": DTCSeverity.HIGH,       # Catalyst efficiency
    "P0171": DTCSeverity.MEDIUM,     # System too lean
    "P0172": DTCSeverity.MEDIUM,     # System too rich
    "P0401": DTCSeverity.LOW,        # EGR insufficient
    "P0128": DTCSeverity.LOW,        # Coolant thermostat
}


def _mock_classify_dtc(code: str) -> ZeroShotClassification:
    """Rule-based DTC subsystem classification (no ML model needed)."""
    prefix = code[:2].upper()
    subsystem = _DTC_SUBSYSTEM_RULES.get(prefix, SubSystem.UNKNOWN)

    # Deterministic confidence based on code hash
    h = int(hashlib.md5(code.encode()).hexdigest(), 16)
    confidence = 0.65 + (h % 30) / 100.0  # 0.65 – 0.94

    all_scores = {s.value: round(0.1 + (int(hashlib.md5((code + s.value).encode()).hexdigest(), 16) % 20) / 100, 3)
                  for s in SubSystem if s != SubSystem.UNKNOWN}
    all_scores[subsystem.value] = round(confidence, 3)

    return ZeroShotClassification(
        code=code,
        subsystem=subsystem,
        confidence=round(confidence, 3),
        all_scores=all_scores,
    )


def _mock_summarize(text: str) -> str:
    """Stub summarizer — returns first 2 sentences."""
    sentences = [s.strip() for s in text.split(".") if s.strip()]
    summary = ". ".join(sentences[:2])
    return summary + "." if summary else "Diagnostic summary unavailable."


def _mock_generate_recommendations(dtc_codes: List[str], subsystems: List[SubSystem]) -> List[str]:
    """Stub recommendation generator."""
    recs = []
    subsystem_set = set(subsystems)
    if SubSystem.ENGINE in subsystem_set:
        recs.append("Inspect engine management system. Check spark plugs and ignition coils.")
    if SubSystem.EMISSIONS in subsystem_set:
        recs.append("Inspect catalytic converter and oxygen sensors. Check for exhaust leaks.")
    if SubSystem.TRANSMISSION in subsystem_set:
        recs.append("Check transmission fluid level and condition. Inspect solenoids.")
    if SubSystem.CHASSIS in subsystem_set:
        recs.append("Inspect brake system, wheel speed sensors, and suspension components.")
    if SubSystem.ELECTRICAL in subsystem_set:
        recs.append("Check battery, alternator, and CAN bus network integrity.")
    if not recs:
        recs.append("Perform full vehicle inspection. Consult factory service manual.")
    recs.append(f"Clear DTCs and road-test vehicle after repairs: {', '.join(dtc_codes)}.")
    return recs


# ---------------------------------------------------------------------------
# Real HuggingFace pipeline (optional — disabled by default)
# ---------------------------------------------------------------------------

_zero_shot_pipeline = None
_summarization_pipeline = None


def _get_zero_shot_pipeline():
    global _zero_shot_pipeline
    if _zero_shot_pipeline is None:
        from transformers import pipeline
        logger.info("Loading zero-shot classification model...")
        _zero_shot_pipeline = pipeline(
            "zero-shot-classification",
            model="facebook/bart-large-mnli",
            cache_dir=settings.hf_cache_dir,
        )
    return _zero_shot_pipeline


def _get_summarization_pipeline():
    global _summarization_pipeline
    if _summarization_pipeline is None:
        from transformers import pipeline
        logger.info("Loading summarization model...")
        _summarization_pipeline = pipeline(
            "summarization",
            model="facebook/bart-large-cnn",
            cache_dir=settings.hf_cache_dir,
        )
    return _summarization_pipeline


def _real_classify_dtc(code: str, description: str) -> ZeroShotClassification:
    """HuggingFace zero-shot classification for DTC code."""
    pipe = _get_zero_shot_pipeline()
    hypothesis = "This fault code is related to the {} system of the vehicle."
    result = pipe(
        f"{code}: {description}",
        candidate_labels=SUBSYSTEM_LABELS,
        hypothesis_template=hypothesis,
    )
    top_label = result["labels"][0]
    top_score = result["scores"][0]
    all_scores = dict(zip(result["labels"], result["scores"]))

    return ZeroShotClassification(
        code=code,
        subsystem=SubSystem(top_label),
        confidence=round(top_score, 3),
        all_scores={k: round(v, 3) for k, v in all_scores.items()},
    )


def _real_summarize(text: str) -> str:
    """HuggingFace summarization for diagnostic logs."""
    pipe = _get_summarization_pipeline()
    # BART has 1024 token input limit — truncate text
    truncated = text[:2000]
    result = pipe(truncated, max_length=150, min_length=40, do_sample=False)
    return result[0]["summary_text"]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

class AIEngine:
    """
    Facade for all HuggingFace AI operations.
    Switches between mock and real inference based on settings.
    """

    def classify_dtc(self, code: str) -> ZeroShotClassification:
        """Classify a DTC code into an automotive subsystem."""
        if settings.hf_use_mock:
            return _mock_classify_dtc(code)

        dtc_db = get_dtc_db()
        description = dtc_db.get(code, {}).get("description", code)
        try:
            return _real_classify_dtc(code, description)
        except Exception as exc:
            logger.warning("Real classification failed, falling back to mock", error=str(exc))
            return _mock_classify_dtc(code)

    def summarize_diagnostic_log(self, log_text: str) -> str:
        """Summarize a multi-signal diagnostic log into a technician brief."""
        if settings.hf_use_mock:
            return _mock_summarize(log_text)
        try:
            return _real_summarize(log_text)
        except Exception as exc:
            logger.warning("Real summarization failed, falling back to mock", error=str(exc))
            return _mock_summarize(log_text)

    def generate_recommendations(self, dtc_codes: List[str], subsystems: List[SubSystem]) -> List[str]:
        """Generate maintenance recommendations for detected faults."""
        return _mock_generate_recommendations(dtc_codes, subsystems)

    def determine_severity(self, classifications: List[ZeroShotClassification]) -> DTCSeverity:
        """Determine overall fault severity from classified DTCs."""
        from app.models.schemas import DTCSeverity
        dtc_db = get_dtc_db()
        worst = DTCSeverity.LOW
        severity_order = [DTCSeverity.LOW, DTCSeverity.MEDIUM, DTCSeverity.HIGH, DTCSeverity.CRITICAL]

        for cls in classifications:
            # Check known severity rules first
            if cls.code in _DTC_SEVERITY_RULES:
                sev = _DTC_SEVERITY_RULES[cls.code]
            elif cls.confidence > 0.85:
                sev = DTCSeverity.HIGH
            elif cls.confidence > 0.7:
                sev = DTCSeverity.MEDIUM
            else:
                sev = DTCSeverity.LOW

            if severity_order.index(sev) > severity_order.index(worst):
                worst = sev

        return worst

    def urgency_label(self, severity: DTCSeverity) -> str:
        return {
            DTCSeverity.LOW: "Schedule at next regular service interval",
            DTCSeverity.MEDIUM: "Schedule service within 2 weeks",
            DTCSeverity.HIGH: "Schedule service within 3 days",
            DTCSeverity.CRITICAL: "Immediate service required — do not drive",
        }[severity]


# Application-wide singleton
ai_engine = AIEngine()
