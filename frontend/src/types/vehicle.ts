/**
 * TypeScript types for AutoSense AI
 * Mirrors the Pydantic schemas from the backend.
 */

export type VehicleStatus = "ok" | "warning" | "critical" | "offline";

export type SubSystem =
  | "Engine"
  | "Transmission"
  | "Chassis"
  | "Electrical"
  | "ADAS"
  | "Emissions"
  | "Unknown";

export type DTCSeverity = "low" | "medium" | "high" | "critical";

// ---------------------------------------------------------------------------
// Vehicle
// ---------------------------------------------------------------------------

export interface VehicleSignals {
  engine_rpm: number;
  coolant_temp_c: number;
  throttle_pct: number;
  vehicle_speed_kph: number;
  battery_voltage_v: number;
  lambda_sensor_v: number;
  intake_air_temp_c: number;
  boost_pressure_kpa: number;
  engine_load_pct: number;
  fuel_trim_pct: number;
  mass_airflow_gs: number;
  oil_temp_c: number;
}

export interface TelemetryFrame {
  timestamp: string;
  vehicle_id: string;
  signals: VehicleSignals;
  anomaly_flags: string[];
  anomaly_scores: Record<string, number>;
  health_score: number;
  status: VehicleStatus;
}

export interface VehicleProfile {
  vehicle_id: string;
  vin: string;
  make: string;
  model: string;
  year: number;
  engine_code: string;
  fuel_type: string;
  odometer_km: number;
  status: VehicleStatus;
  active_dtc_count: number;
  health_score: number;
}

// ---------------------------------------------------------------------------
// Diagnostics
// ---------------------------------------------------------------------------

export interface DTCCode {
  code: string;
  description: string;
  subsystem: SubSystem;
  severity: DTCSeverity;
  possible_causes: string[];
  recommended_actions: string[];
  is_active: boolean;
}

export interface ZeroShotClassification {
  code: string;
  subsystem: SubSystem;
  confidence: number;
  all_scores: Record<string, number>;
}

export interface FaultAnalysisResult {
  vehicle_id: string;
  dtc_codes: string[];
  classifications: ZeroShotClassification[];
  summary: string;
  overall_severity: DTCSeverity;
  estimated_repair_urgency: string;
  analyzed_at: string;
}

// ---------------------------------------------------------------------------
// Reports
// ---------------------------------------------------------------------------

export interface MaintenanceReport {
  report_id: string;
  vehicle_id: string;
  generated_at: string;
  vehicle_profile: VehicleProfile;
  active_dtcs: DTCCode[];
  fault_analysis: FaultAnalysisResult | null;
  telemetry_summary: string;
  recommendations: string[];
  estimated_service_cost_eur?: number;
  next_service_due_km?: number;
}
