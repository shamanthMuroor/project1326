"""
OBD-II Processor — SAE J1979 PID Decoder

Decodes raw OBD-II PID values and maps DTC codes to human-readable
descriptions using the local dtc_codes.json database.

References:
  - SAE J1979: OBD-II On-Board Diagnostics Standard
  - ISO 15031-5: Communication between vehicle and external test equipment
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import structlog

from app.models.schemas import DTCCode, SubSystem, DTCSeverity

logger = structlog.get_logger(__name__)

# ---------------------------------------------------------------------------
# PID decode formulas (SAE J1979 Mode 01)
# ---------------------------------------------------------------------------

def decode_pid_05(raw: int) -> float:
    """Coolant temperature: A - 40 [°C]"""
    return raw - 40

def decode_pid_0c(a: int, b: int) -> float:
    """Engine RPM: (256*A + B) / 4 [RPM]"""
    return (256 * a + b) / 4.0

def decode_pid_0d(raw: int) -> float:
    """Vehicle speed: A [km/h]"""
    return float(raw)

def decode_pid_11(raw: int) -> float:
    """Throttle position: A * 100 / 255 [%]"""
    return raw * 100.0 / 255.0

def decode_pid_04(raw: int) -> float:
    """Calculated engine load: A * 100 / 255 [%]"""
    return raw * 100.0 / 255.0

def decode_pid_10(a: int, b: int) -> float:
    """MAF air flow rate: (256*A + B) / 100 [g/s]"""
    return (256 * a + b) / 100.0

def decode_pid_14(a: int, b: int) -> tuple:
    """O2 Sensor 1: voltage A/200, short-term fuel trim (B-128)*100/128 [%]"""
    voltage = a / 200.0
    trim = (b - 128) * 100.0 / 128.0
    return voltage, trim


# ---------------------------------------------------------------------------
# DTC database
# ---------------------------------------------------------------------------

_dtc_db: Optional[dict] = None

def _get_dtc_db() -> dict:
    global _dtc_db
    if _dtc_db is not None:
        return _dtc_db

    candidates = [
        Path("/app/data/dtc_codes.json"),
        Path(__file__).parent.parent.parent.parent / "data" / "dtc_codes.json",
    ]
    for path in candidates:
        if path.exists():
            with open(path, encoding="utf-8") as f:
                entries = json.load(f)
            _dtc_db = {e["code"]: e for e in entries}
            logger.info("DTC database loaded", count=len(_dtc_db))
            return _dtc_db

    logger.warning("DTC database not found, using empty fallback")
    _dtc_db = {}
    return _dtc_db


def decode_dtc(code: str) -> DTCCode:
    """
    Decode a DTC code string into a structured DTCCode object.

    Looks up description and metadata from the DTC database.
    Falls back to auto-generated description if code not found.
    """
    db = _get_dtc_db()
    entry = db.get(code.upper())

    if entry:
        return DTCCode(
            code=code.upper(),
            description=entry.get("description", f"Unknown fault: {code}"),
            subsystem=SubSystem(entry.get("subsystem", SubSystem.UNKNOWN.value)),
            severity=DTCSeverity(entry.get("severity", DTCSeverity.MEDIUM.value)),
            possible_causes=entry.get("possible_causes", []),
            recommended_actions=entry.get("recommended_actions", []),
            is_active=True,
        )

    # Auto-generate from code prefix
    prefix = code[0].upper()
    subsystem_map = {"P": SubSystem.ENGINE, "C": SubSystem.CHASSIS,
                     "B": SubSystem.ELECTRICAL, "U": SubSystem.ELECTRICAL}
    subsystem = subsystem_map.get(prefix, SubSystem.UNKNOWN)

    return DTCCode(
        code=code.upper(),
        description=f"Diagnostic Trouble Code {code.upper()}",
        subsystem=subsystem,
        severity=DTCSeverity.MEDIUM,
        possible_causes=["Refer to OEM service manual for detailed diagnosis"],
        recommended_actions=["Perform full diagnostic scan with factory scan tool"],
        is_active=True,
    )
