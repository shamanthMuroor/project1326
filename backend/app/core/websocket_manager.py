"""
WebSocket connection manager.
Tracks active connections per vehicle and broadcasts telemetry frames.
"""

from __future__ import annotations

import json
from collections import defaultdict
from typing import Dict, List

from fastapi import WebSocket
import structlog

logger = structlog.get_logger(__name__)


class ConnectionManager:
    """Thread-safe (asyncio-safe) WebSocket connection manager."""

    def __init__(self):
        # vehicle_id -> list of active WebSocket connections
        self._connections: Dict[str, List[WebSocket]] = defaultdict(list)

    async def connect(self, vehicle_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[vehicle_id].append(websocket)
        logger.info("WebSocket connected", vehicle_id=vehicle_id,
                    total=len(self._connections[vehicle_id]))

    def disconnect(self, vehicle_id: str, websocket: WebSocket) -> None:
        connections = self._connections.get(vehicle_id, [])
        if websocket in connections:
            connections.remove(websocket)
        logger.info("WebSocket disconnected", vehicle_id=vehicle_id,
                    remaining=len(connections))

    async def broadcast(self, vehicle_id: str, data: dict) -> None:
        """Broadcast a JSON payload to all subscribers of a vehicle."""
        connections = self._connections.get(vehicle_id, [])
        dead: List[WebSocket] = []
        for ws in connections:
            try:
                await ws.send_text(json.dumps(data))
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(vehicle_id, ws)

    async def broadcast_all(self, data: dict) -> None:
        """Broadcast to all connected clients across all vehicles."""
        for vehicle_id in list(self._connections.keys()):
            await self.broadcast(vehicle_id, data)

    @property
    def active_vehicle_ids(self) -> List[str]:
        return [vid for vid, conns in self._connections.items() if conns]


# Application-wide singleton
manager = ConnectionManager()
