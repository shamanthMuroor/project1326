"""WebSocket route for real-time telemetry streaming."""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import structlog

from app.core.websocket_manager import manager

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.websocket("/ws/telemetry/{vehicle_id}")
async def telemetry_websocket(websocket: WebSocket, vehicle_id: str):
    """
    WebSocket endpoint — streams CAN bus telemetry at ~10Hz.

    Connect with:  ws://localhost:8000/ws/telemetry/{vehicle_id}

    Each message is a JSON-encoded TelemetryFrame.
    """
    await manager.connect(vehicle_id, websocket)
    try:
        while True:
            # Keep connection alive — actual data is pushed by CAN simulator
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(vehicle_id, websocket)
        logger.info("Client disconnected", vehicle_id=vehicle_id)
