# AutoSense AI — API Reference

Base URL: `http://localhost:8000`
Interactive docs: `http://localhost:8000/docs` (Swagger UI)

---

## Health Check

### `GET /health`
Returns service health status.

**Response:**
```json
{
  "status": "ok",
  "service": "autosense-ai",
  "version": "1.0.0"
}
```

---

## Vehicles

### `GET /api/v1/vehicles`
List all monitored vehicles with current health scores.

**Response:** `VehicleProfile[]`
```json
[
  {
    "vehicle_id": "VIN-DE-001",
    "vin": "WPOZZZ99ZTS392124",
    "make": "Porsche",
    "model": "911 Carrera S",
    "year": 2023,
    "engine_code": "MA1.01",
    "fuel_type": "gasoline",
    "odometer_km": 12450.0,
    "status": "ok",
    "active_dtc_count": 1,
    "health_score": 85
  }
]
```

### `GET /api/v1/vehicles/{vehicle_id}`
Get a specific vehicle profile.

**Path params:** `vehicle_id` — e.g. `VIN-DE-001`

### `GET /api/v1/vehicles/{vehicle_id}/health`
Get vehicle health summary.

**Response:**
```json
{
  "vehicle_id": "VIN-DE-001",
  "health_score": 85,
  "status": "ok",
  "active_dtc_count": 1
}
```

---

## Telemetry

### `GET /api/v1/telemetry/{vehicle_id}/latest`
Get a single fresh telemetry frame (REST polling fallback).

**Response:** `TelemetryFrame`
```json
{
  "timestamp": "2026-02-28T23:00:00.123Z",
  "vehicle_id": "VIN-DE-001",
  "signals": {
    "engine_rpm": 2340.5,
    "coolant_temp_c": 88.2,
    "throttle_pct": 23.1,
    "vehicle_speed_kph": 85.4,
    "battery_voltage_v": 14.11,
    "lambda_sensor_v": 0.423,
    "intake_air_temp_c": 31.2,
    "boost_pressure_kpa": 145.3,
    "engine_load_pct": 34.8,
    "fuel_trim_pct": 1.56,
    "mass_airflow_gs": 18.45,
    "oil_temp_c": 96.3
  },
  "anomaly_flags": [],
  "anomaly_scores": {},
  "health_score": 85,
  "status": "ok"
}
```

### `GET /api/v1/telemetry/{vehicle_id}/history?hours=1`
Retrieve historical telemetry from database.

**Query params:**
- `hours` (float, 0.1–24.0) — hours of history to return

### `WS /ws/telemetry/{vehicle_id}`
WebSocket for real-time telemetry streaming at ~10Hz.

**Connect:** `ws://localhost:8000/ws/telemetry/VIN-DE-001`

Each message is a JSON-encoded `TelemetryFrame` (same schema as above).

---

## Diagnostics

### `GET /api/v1/diagnostics/dtc/{code}`
Decode a DTC fault code.

**Path params:** `code` — e.g. `P0300`

**Response:** `DTCCode`
```json
{
  "code": "P0300",
  "description": "Random/Multiple Cylinder Misfire Detected",
  "subsystem": "Engine",
  "severity": "critical",
  "possible_causes": [
    "Faulty spark plugs or ignition coils",
    "Fuel delivery issues"
  ],
  "recommended_actions": [
    "Inspect and replace spark plugs",
    "Do not drive — risk of catalytic converter damage"
  ],
  "is_active": true
}
```

### `POST /api/v1/diagnostics/analyze`
AI-powered fault analysis using HuggingFace zero-shot classification.

**Request body:** `FaultAnalysisRequest`
```json
{
  "vehicle_id": "VIN-DE-002",
  "dtc_codes": ["P0420", "P0171"],
  "signal_snapshot": {
    "engine_rpm": 1800,
    "coolant_temp_c": 92
  },
  "include_recommendations": true
}
```

**Response:** `FaultAnalysisResult`
```json
{
  "vehicle_id": "VIN-DE-002",
  "dtc_codes": ["P0420", "P0171"],
  "classifications": [
    {
      "code": "P0420",
      "subsystem": "Emissions",
      "confidence": 0.82,
      "all_scores": {
        "Engine": 0.11,
        "Emissions": 0.82,
        "Transmission": 0.03
      }
    }
  ],
  "summary": "Vehicle VIN-DE-002 has emissions-related faults. Catalytic converter efficiency is below threshold.",
  "overall_severity": "high",
  "estimated_repair_urgency": "Schedule service within 3 days",
  "analyzed_at": "2026-02-28T23:00:00Z"
}
```

---

## Reports

### `POST /api/v1/reports/generate`
Generate a comprehensive AI maintenance report.

**Request body:** `ReportRequest`
```json
{
  "vehicle_id": "VIN-DE-002",
  "include_telemetry_summary": true,
  "include_dtc_analysis": true,
  "include_recommendations": true,
  "technician_notes": "Customer reports hesitation on acceleration."
}
```

**Response:** `MaintenanceReport` (full structured report)

### `GET /api/v1/reports/{report_id}`
Retrieve a previously generated report.

---

## Error Responses

```json
{
  "detail": "Vehicle 'VIN-XX-999' not found"
}
```

HTTP status codes:
- `200` — Success
- `404` — Resource not found
- `422` — Validation error (invalid DTC format, missing fields)
- `500` — Internal server error
