# AutoSense AI — System Architecture

## Overview

AutoSense AI is designed using an **AUTOSAR-inspired layered architecture** — a pattern
familiar to automotive software engineers at Bosch, Continental, and all major OEMs.

## Layer Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    Application Layer                         │
│   FastAPI REST Routes · WebSocket Handlers · Pydantic I/O   │
├─────────────────────────────────────────────────────────────┤
│                    Service Layer                             │
│   CANBusSimulator · AIEngine · AnomalyDetector              │
│   OBDProcessor · ReportGenerator                            │
├─────────────────────────────────────────────────────────────┤
│                    Protocol Layer                            │
│   DBCParser · OBD-II PID Decoders · DTC Database           │
│   SAE J1979 · ISO 14229 · CAN 2.0B (ISO 11898)             │
├─────────────────────────────────────────────────────────────┤
│                    Infrastructure Layer                      │
│   SQLAlchemy (SQLite/PostgreSQL) · WebSocket Manager        │
│   Pydantic Settings · structlog · Docker                    │
└─────────────────────────────────────────────────────────────┘
```

## Service Descriptions

### CANBusSimulator
Generates realistic CAN bus telemetry for multiple vehicles at configurable frequency (default: 10Hz).

**Signal modelling:**
- Engine RPM follows throttle position with first-order lag
- Coolant temperature uses exponential warm-up curve (cold start → operating temp)
- O2/lambda sensor shows stoichiometric oscillation (~1Hz for closed-loop fueling)
- Fault injection: overheating, lambda failure, alternator degradation

**CAN frame format (ISO 11898):**
```
| SOF | 11-bit ID | RTR | IDE | r0 | DLC (4 bits) | Data (0-8 bytes) | CRC | ACK | EOF |
```

### AIEngine
HuggingFace Transformers integration with mock/real switching.

**Pipelines:**

| Task | Model | Input | Output |
|------|-------|-------|--------|
| `zero-shot-classification` | `facebook/bart-large-mnli` | DTC code + description | Subsystem label + confidence |
| `summarization` | `facebook/bart-large-cnn` | Diagnostic log text | Technician brief |

**Mock mode** (default, `HF_USE_MOCK=true`):
- Uses rule-based DTC prefix matching for classification
- Returns first 2 sentences for summarization
- Enables zero-download CI/demo operation

**Real mode** (`HF_USE_MOCK=false`):
- Downloads models to `HF_CACHE_DIR` on first run
- Requires ~3GB disk space, ~4GB RAM (CPU inference)
- GPU optional — reduces inference time from ~5s to ~0.1s

### AnomalyDetector
Statistical signal monitoring using rolling Z-score algorithm.

**Algorithm:**
```python
z_score = |value - rolling_mean| / rolling_std
anomaly = z_score > threshold (default: 2.5)
```

**Augmented with hard safety bounds** (ISO 26262 inspired):
- Values outside hard bounds → immediate flag regardless of Z-score
- Example: coolant_temp > 130°C → safety-critical anomaly

### DBCParser
Vector DBC format parser for CAN message/signal description files.

Supports:
- `BO_` (message) declarations with 11-bit and 29-bit frame IDs
- `SG_` (signal) declarations with:
  - Bit start position and length
  - Byte order (Intel/Motorola — little/big endian)
  - Sign (signed/unsigned two's complement)
  - Scale factor and offset
  - Physical min/max range
  - Engineering unit
- `CM_` (comment) annotations for message and signal descriptions
- Signal physical value decoding from raw CAN data bytes

## Data Flow

```
Vehicle ECUs
    │
    ▼
CAN Bus (ISO 11898, 500kbit/s)
    │
    ▼
CANBusSimulator (Python asyncio)
    │
    ├──► AnomalyDetector (Z-score per signal)
    │
    ├──► Health Score Calculator
    │
    └──► WebSocket Broadcast (ConnectionManager)
              │
              ▼
         React Dashboard (10Hz update)
              │
              ├── TelemetryPanel (Recharts)
              ├── HealthGauge
              └── Anomaly Alert Feed

User → "AI Analyze" → POST /api/v1/diagnostics/analyze
                            │
                            ▼
                       AIEngine.classify_dtc()
                       facebook/bart-large-mnli
                       zero-shot-classification
                            │
                            ▼
                       FaultAnalysisResult (JSON)
                            │
                            ▼
                       FaultCodePanel + AIInsightPanel

User → "Generate Report" → POST /api/v1/reports/generate
                                 │
                                 ├── AIEngine.classify_dtc()
                                 ├── AIEngine.summarize_diagnostic_log()
                                 ├── AIEngine.generate_recommendations()
                                 └── GeneratedReport (SQLite)
```

## Database Schema

```sql
-- Diagnostic events
CREATE TABLE diagnostic_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_id TEXT NOT NULL,
    dtc_code TEXT NOT NULL,
    description TEXT NOT NULL,
    subsystem TEXT,
    severity TEXT NOT NULL,
    ai_confidence REAL,
    is_active BOOLEAN DEFAULT TRUE,
    detected_at DATETIME,
    resolved_at DATETIME
);

-- Telemetry snapshots (1Hz sample)
CREATE TABLE telemetry_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_id TEXT NOT NULL,
    timestamp DATETIME NOT NULL,
    signals JSON NOT NULL,
    health_score INTEGER NOT NULL,
    anomaly_flags JSON DEFAULT '[]'
);

-- Generated reports
CREATE TABLE generated_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id TEXT UNIQUE NOT NULL,
    vehicle_id TEXT NOT NULL,
    generated_at DATETIME,
    report_json TEXT NOT NULL
);
```

## Scalability Considerations

| Bottleneck | Current (Demo) | Production |
|------------|---------------|------------|
| Telemetry stream | WebSocket + asyncio | Apache Kafka topics |
| Telemetry storage | SQLite | InfluxDB / TimescaleDB |
| AI inference | Synchronous FastAPI route | Celery/Redis task queue |
| State storage | In-memory dict | Redis |
| Deployment | Docker Compose | Kubernetes (Helm chart) |
| V2C protocol | WebSocket | MQTT (Eclipse Mosquitto / AWS IoT) |

## Security Considerations

- API input validated by Pydantic v2 (strict mode)
- DTC code format enforced by regex (`^[PBCU][0-9A-F]{4}$`)
- No secrets in source — environment variable injection via `.env`
- CORS configured explicitly (no wildcard in production)
- WebSocket connections are per-vehicle-ID scoped
- SQL injection impossible — SQLAlchemy ORM with parameterized queries
