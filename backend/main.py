"""
AutoSense AI — FastAPI Application Entry Point

Initializes the FastAPI app, registers routers, configures CORS,
and starts background tasks (CAN bus simulation loop).
"""

from contextlib import asynccontextmanager
import asyncio

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import structlog

from app.core.config import settings
from app.core.websocket_manager import manager
from app.api.routes import diagnostics, telemetry, reports, vehicles
from app.services.can_bus_simulator import CANBusSimulator
from app.database import init_db

logger = structlog.get_logger(__name__)

# ---------------------------------------------------------------------------
# CAN bus simulator singleton — runs in background as an asyncio task
# ---------------------------------------------------------------------------
can_simulator = CANBusSimulator()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup / shutdown hooks."""
    logger.info("AutoSense AI starting up", version="1.0.0", env=settings.app_env)
    await init_db()
    # Start CAN bus simulation in background
    sim_task = asyncio.create_task(can_simulator.run(manager))
    yield
    # Graceful shutdown
    sim_task.cancel()
    try:
        await sim_task
    except asyncio.CancelledError:
        pass
    logger.info("AutoSense AI shut down cleanly")


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(
    title="AutoSense AI",
    description=(
        "Intelligent Automotive Diagnostics & Predictive Maintenance Platform. "
        "Combines CAN bus telemetry (ISO 11898, SAE J1979) with HuggingFace AI "
        "for real-time fault classification, anomaly detection, and automated "
        "maintenance report generation."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(vehicles.router, prefix="/api/v1/vehicles", tags=["Vehicles"])
app.include_router(telemetry.router, prefix="/api/v1/telemetry", tags=["Telemetry"])
app.include_router(diagnostics.router, prefix="/api/v1/diagnostics", tags=["Diagnostics"])
app.include_router(reports.router, prefix="/api/v1/reports", tags=["Reports"])

# WebSocket endpoint — mounted at root level for simplicity
from app.api.routes.ws import router as ws_router  # noqa: E402
app.include_router(ws_router)


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok", "service": "autosense-ai", "version": "1.0.0"}
