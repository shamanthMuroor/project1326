# AutoSense AI — Intelligent Automotive Diagnostics & Predictive Maintenance Platform

> **Portfolio-Grade Project · 2026 Job Market · Automotive / Systems / Software Engineering**

[![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110-009688?logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0-3178C6?logo=typescript)](https://typescriptlang.org)
[![HuggingFace](https://img.shields.io/badge/🤗_HuggingFace-Transformers-FFD21E)](https://huggingface.co/models)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)](https://docker.com)

---

## 🚗 What Is AutoSense AI?

**AutoSense AI** is a full-stack, AI-powered vehicle health monitoring and predictive maintenance platform that ingests real-time CAN bus telemetry, detects anomalies, classifies fault codes using large language models, and generates human-readable technical service reports — all through a live dashboard.

It solves a real, billion-dollar problem: **unplanned vehicle downtime costs fleet operators and OEMs millions per year**. AutoSense AI shifts maintenance from reactive to predictive by combining embedded-grade CAN/OBD-II protocol handling with cloud-grade AI inference — exactly the cross-domain skill set that Porsche, Bosch, Continental, Mercedes-Benz, Audi, and Rohde & Schwarz are hiring for.

---

## 🧠 HuggingFace AI Tasks Integrated

| Task | Model | Use Case |
|------|-------|----------|
| **Zero-Shot Classification** | `facebook/bart-large-mnli` | Classify any OBD-II DTC fault code into automotive subsystem (Engine, Transmission, Chassis, Electrical, ADAS) without fine-tuning |
| **Summarization** | `facebook/bart-large-cnn` | Compress multi-signal diagnostic logs into a concise technician brief |
| **Text Generation** | `microsoft/phi-2` | Generate structured maintenance action plans and service recommendations |
| **Sentence Similarity** | `sentence-transformers/all-MiniLM-L6-v2` | Find historical repairs similar to current fault signature for parts recommendation |
| **Token Classification (NER)** | `dslim/bert-base-NER` | Extract component names and part numbers from free-text service notes |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        AutoSense AI                              │
├──────────────────────────┬──────────────────────────────────────┤
│      Frontend (React)    │           Backend (FastAPI)           │
│                          │                                       │
│  ┌──────────────────┐    │   ┌─────────────────────────────┐    │
│  │  Live Dashboard  │◄───┼──►│  WebSocket Telemetry Stream │    │
│  │  Recharts / TS   │    │   └──────────────┬──────────────┘    │
│  └──────────────────┘    │                  │                    │
│  ┌──────────────────┐    │   ┌──────────────▼──────────────┐    │
│  │  DTC Fault Panel │◄───┼──►│  CAN Bus Simulator (ISO 11898│    │
│  └──────────────────┘    │   │  + OBD-II SAE J1979 PIDs)   │    │
│  ┌──────────────────┐    │   └──────────────┬──────────────┘    │
│  │  AI Insight Feed │◄───┼──►│  Anomaly Detector (Z-Score +│    │
│  └──────────────────┘    │   │  Rolling Window)             │    │
│  ┌──────────────────┐    │   └──────────────┬──────────────┘    │
│  │  Report Modal    │◄───┼──►│  HuggingFace AI Engine       │    │
│  └──────────────────┘    │   │  (Zero-Shot / Summarization  │    │
│                          │   │   / Text Generation)          │    │
│                          │   └──────────────┬──────────────┘    │
│                          │                  │                    │
│                          │   ┌──────────────▼──────────────┐    │
│                          │   │  SQLite (dev) / PostgreSQL   │    │
│                          │   │  (prod)  — Diagnostic Events │    │
│                          │   └─────────────────────────────┘    │
└──────────────────────────┴──────────────────────────────────────┘
           Docker Compose · Nginx Reverse Proxy
```

### AUTOSAR-Inspired Layered Service Design

```
┌──────────────────────────────────────────────────┐
│           Application Layer (FastAPI Routes)      │
├──────────────────────────────────────────────────┤
│         Service Layer (Business Logic)            │
│  CANBusSimulator │ AIEngine │ AnomalyDetector     │
├──────────────────────────────────────────────────┤
│         Protocol Layer (OBD-II / UDS / DBC)       │
│  OBDProcessor │ DBCParser │ DTCDecoder            │
├──────────────────────────────────────────────────┤
│         Infrastructure (DB · WebSocket · Config)  │
└──────────────────────────────────────────────────┘
```

---

## 🛠️ Tech Stack

### Backend
| Technology | Role | Enterprise Usage |
|------------|------|-----------------|
| **Python 3.11** | Core runtime | Bosch, Continental |
| **FastAPI** | REST + WebSocket API | Industry standard |
| **HuggingFace Transformers** | AI inference | Google, Microsoft |
| **python-can** | CAN bus interface | Automotive OEM standard |
| **SQLAlchemy + SQLite/PostgreSQL** | Persistence | Enterprise DB layer |
| **Pydantic v2** | Schema validation | Production APIs |
| **asyncio + uvicorn** | Async runtime | High-throughput services |

### Frontend
| Technology | Role | Enterprise Usage |
|------------|------|-----------------|
| **React 18** | UI framework | Meta, Airbnb |
| **TypeScript** | Type safety | Microsoft, Google |
| **TailwindCSS** | Utility-first styling | Vercel, Shopify |
| **Recharts** | Telemetry visualization | Production dashboards |
| **Zustand** | Lightweight state | Modern React apps |

### Infrastructure
| Technology | Role | Enterprise Usage |
|------------|------|-----------------|
| **Docker + Compose** | Containerization | All major OEMs |
| **Nginx** | Reverse proxy | Production deployments |
| **GitHub Actions** | CI/CD | Enterprise DevOps |

### Automotive Standards Implemented
- **SAE J1979** — OBD-II diagnostic PIDs
- **ISO 11898** — CAN 2.0B frame format
- **ISO 15765** — CAN-TP (transport protocol over CAN)
- **ISO 14229** — UDS (Unified Diagnostic Services) DTC format
- **Vector DBC** — CAN database file format (used at Bosch, Continental)

---

## 🚀 Quick Start

### Prerequisites
- Docker 24+ and Docker Compose v2
- OR: Python 3.11+, Node.js 20+

### Run with Docker (Recommended)

```bash
git clone https://github.com/shamanthMuroor/project1326.git autosense-ai
cd autosense-ai
docker compose up --build
```

Open **http://localhost:3000** for the dashboard.
API docs: **http://localhost:8000/docs**

### Run Locally (Development)

**Backend:**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm start
```

---

## 📡 API Reference

### WebSocket — Real-Time Telemetry
```
ws://localhost:8000/ws/telemetry/{vehicle_id}
```
Streams JSON frames at ~10Hz:
```json
{
  "timestamp": "2026-02-28T23:00:00.123Z",
  "vehicle_id": "VIN-DE-002",
  "signals": {
    "engine_rpm": 2340,
    "coolant_temp_c": 91.2,
    "throttle_pct": 23.5,
    "lambda_sensor_v": 0.45,
    "battery_voltage_v": 14.1,
    "boost_pressure_kpa": 152.3
  },
  "anomaly_flags": ["coolant_temp_c"],
  "health_score": 87
}
```

### REST Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/vehicles` | List all monitored vehicles |
| `GET` | `/api/v1/vehicles/{id}/health` | Current health score + active DTCs |
| `POST` | `/api/v1/diagnostics/analyze` | AI-powered fault analysis (zero-shot) |
| `GET` | `/api/v1/diagnostics/dtc/{code}` | Decode DTC fault code |
| `POST` | `/api/v1/reports/generate` | Generate PDF maintenance report |
| `GET` | `/api/v1/telemetry/{id}/history` | Historical signal data |

---

## 📊 Key Features

### 🔴 Real-Time CAN Bus Telemetry
- Simulates 12+ automotive signals using realistic waveforms (engine RPM, coolant temperature, throttle position, O2/lambda sensor, battery voltage, boost pressure, intake air temperature)
- Models realistic fault injection: overheating coolant, lambda sensor degradation, alternator failure
- CAN frame encoding in standard ISO 11898 format with 11-bit arbitration IDs

### 🤖 AI-Powered Fault Classification (Zero-Shot)
- No fine-tuning required — `facebook/bart-large-mnli` classifies any DTC into subsystems
- Outputs confidence scores per category (Engine, Transmission, Chassis, Electrical, ADAS, Emissions)
- Works on novel/unknown fault codes out of the box

### 📝 Automated Maintenance Report Generation
- Uses `facebook/bart-large-cnn` to summarize multi-hour diagnostic logs
- Generates service recommendations in human-readable English
- Exportable as structured JSON (ready for integration with SAP, dealer management systems)

### 🚨 Statistical Anomaly Detection
- Z-score and rolling-window IQR anomaly detection per signal
- Configurable sensitivity per signal type
- Produces `anomaly_score` and flags signals crossing safety thresholds

### 🏎️ Vehicle Health Score
- Composite 0–100 score weighting: active DTCs, anomaly count, signal deviation from nominal
- Color-coded RAG (Red/Amber/Green) status aligned with ISO 26262 ASIL thinking

---

## 📁 Project Structure

```
autosense-ai/
├── backend/
│   ├── app/
│   │   ├── api/routes/        # FastAPI route handlers
│   │   ├── core/              # Config, WebSocket manager
│   │   ├── models/            # Pydantic schemas & DB models
│   │   ├── services/          # Business logic (CAN, AI, anomaly)
│   │   └── utils/             # DBC parser, OBD helpers
│   ├── main.py                # FastAPI application entry point
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── components/        # Dashboard, TelemetryPanel, FaultCodePanel
│       ├── hooks/             # useVehicleTelemetry (WebSocket hook)
│       ├── services/          # Axios API client
│       └── types/             # TypeScript vehicle/diagnostic types
├── data/
│   ├── dtc_codes.json         # ISO 14229 DTC reference database (500+ codes)
│   └── vehicle_profiles.json  # Sample vehicle configurations
├── docs/
│   ├── architecture.md        # Detailed system design
│   └── api_reference.md       # Full API documentation
└── docker-compose.yml
```

---

## 🎯 Resume Impact & Portfolio Value

### What This Demonstrates

**Automotive Software Engineering:**
- CAN bus protocol implementation (ISO 11898, SAE J1979)
- OBD-II PID decoding and UDS DTC handling
- Fault code classification and anomaly detection
- Understanding of AUTOSAR-style layered software architecture

**AI/ML Engineering:**
- HuggingFace Transformers integration (5 tasks)
- Zero-shot learning for domain adaptation
- NLP pipeline for technical text generation
- Embedding-based similarity search

**Systems Engineering:**
- Real-time data streaming with WebSockets
- Statistical signal processing (Z-score, rolling IQR)
- Async Python microservice design
- Docker containerization and Nginx configuration

**Full-Stack Engineering:**
- TypeScript + React real-time dashboard
- WebSocket client with reconnection logic
- RESTful API design with OpenAPI/Swagger docs
- Responsive UI with TailwindCSS

### Resume Bullets
```
• Built AutoSense AI, a full-stack automotive diagnostics platform integrating
  HuggingFace zero-shot classification, summarization, and text generation models
  with real-time CAN bus telemetry simulation (ISO 11898, SAE J1979 OBD-II).

• Designed an AUTOSAR-inspired layered service architecture in FastAPI,
  processing 10Hz vehicle telemetry via WebSockets with Z-score anomaly detection
  and a composite vehicle health scoring algorithm.

• Implemented a Vector DBC-compatible CAN message parser and OBD-II PID decoder
  across 12+ automotive signals, containerized with Docker Compose for
  zero-configuration deployment.
```

### Companies This Targets
| Company | Relevance |
|---------|-----------|
| **Porsche AG** | Connected car telemetry, OBD diagnostics |
| **Bosch Mobility** | CAN bus, ECU diagnostics, predictive maintenance |
| **Continental AG** | Automotive software, sensor fusion |
| **Mercedes-Benz** | Fleet health monitoring, MBUX AI |
| **Rohde & Schwarz** | Embedded signal processing, automotive test |
| **Audi/VW Group** | Autonomous driving data pipelines |
| **CARIAD (VW)** | Automotive software platform |
| **Aptiv** | Vehicle architecture, domain controllers |

---

## 🔮 Roadmap / Scalability Extensions

- [ ] **Kafka integration** — Replace WebSocket simulation with real Kafka streams (enterprise data bus)
- [ ] **InfluxDB/TimescaleDB** — Time-series backend for long-term telemetry storage
- [ ] **MQTT broker** — Vehicle-to-cloud (V2C) protocol (used in telematics)
- [ ] **Audio Classification** — `MIT/ast-finetuned-audioset` for engine knock detection from microphone
- [ ] **Fine-tuned model** — Train a domain-specific DTC classifier on automotive fault datasets
- [ ] **CAN hardware integration** — Connect to real `python-can` hardware (Vector CANalyzer-compatible)
- [ ] **AUTOSAR BSW model** — Map services to Basic Software layers
- [ ] **ISO 26262 ASIL tagging** — Annotate signals with functional safety levels

---

## 📄 License

MIT — See [LICENSE](LICENSE)

---

*Built as a technical portfolio project for automotive/systems/software engineering roles in 2026.*
