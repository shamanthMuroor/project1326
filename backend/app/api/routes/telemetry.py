"""Telemetry history and snapshot routes."""

from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.db_models import TelemetrySnapshot
from app.services.can_bus_simulator import can_simulator

router = APIRouter()


@router.get("/{vehicle_id}/latest")
async def get_latest_telemetry(vehicle_id: str):
    """Generate one fresh telemetry frame (non-WebSocket polling fallback)."""
    frame = can_simulator.generate_frame(vehicle_id)
    if frame is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Vehicle '{vehicle_id}' not found")
    return frame


@router.get("/{vehicle_id}/history")
async def get_telemetry_history(
    vehicle_id: str,
    hours: float = Query(default=1.0, ge=0.1, le=24.0, description="Hours of history to retrieve"),
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve historical telemetry snapshots from the database.
    Snapshots are persisted at ~1Hz.
    """
    since = datetime.utcnow() - timedelta(hours=hours)
    result = await db.execute(
        select(TelemetrySnapshot)
        .where(
            TelemetrySnapshot.vehicle_id == vehicle_id,
            TelemetrySnapshot.timestamp >= since,
        )
        .order_by(TelemetrySnapshot.timestamp.asc())
        .limit(3600)  # max 1h at 1Hz
    )
    snapshots = result.scalars().all()
    return {
        "vehicle_id": vehicle_id,
        "from": since.isoformat(),
        "count": len(snapshots),
        "data": [
            {
                "timestamp": s.timestamp.isoformat(),
                "signals": s.signals,
                "health_score": s.health_score,
                "anomaly_flags": s.anomaly_flags,
            }
            for s in snapshots
        ],
    }
