"""Vehicle management routes."""

from typing import List

from fastapi import APIRouter, HTTPException

from app.models.schemas import VehicleProfile
from app.services.can_bus_simulator import can_simulator

router = APIRouter()


@router.get("", response_model=List[VehicleProfile])
async def list_vehicles():
    """List all monitored vehicles with current health scores."""
    return can_simulator.get_all_profiles()


@router.get("/{vehicle_id}", response_model=VehicleProfile)
async def get_vehicle(vehicle_id: str):
    """Get a specific vehicle's profile and health summary."""
    profile = can_simulator.get_profile(vehicle_id)
    if not profile:
        raise HTTPException(status_code=404, detail=f"Vehicle '{vehicle_id}' not found")
    return profile


@router.get("/{vehicle_id}/health")
async def vehicle_health(vehicle_id: str):
    """Get vehicle health score, status, and active anomaly count."""
    profile = can_simulator.get_profile(vehicle_id)
    if not profile:
        raise HTTPException(status_code=404, detail=f"Vehicle '{vehicle_id}' not found")
    return {
        "vehicle_id": vehicle_id,
        "health_score": profile.health_score,
        "status": profile.status,
        "active_dtc_count": profile.active_dtc_count,
    }
