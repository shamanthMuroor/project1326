/**
 * API client using axios.
 * Base URL is read from env or defaults to localhost:8000.
 */

import axios from "axios";
import type {
  VehicleProfile,
  DTCCode,
  FaultAnalysisResult,
  MaintenanceReport,
} from "../types/vehicle";

const BASE_URL =
  process.env.REACT_APP_API_URL || "http://localhost:8000";

const client = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
  headers: { "Content-Type": "application/json" },
});

// ---------------------------------------------------------------------------
// Vehicles
// ---------------------------------------------------------------------------

export const fetchVehicles = (): Promise<VehicleProfile[]> =>
  client.get<VehicleProfile[]>("/api/v1/vehicles").then((r) => r.data);

export const fetchVehicle = (id: string): Promise<VehicleProfile> =>
  client.get<VehicleProfile>(`/api/v1/vehicles/${id}`).then((r) => r.data);

// ---------------------------------------------------------------------------
// Diagnostics
// ---------------------------------------------------------------------------

export const decodeDTC = (code: string): Promise<DTCCode> =>
  client.get<DTCCode>(`/api/v1/diagnostics/dtc/${code}`).then((r) => r.data);

export const analyzeFaults = (
  vehicleId: string,
  dtcCodes: string[],
  signalSnapshot?: Record<string, number>
): Promise<FaultAnalysisResult> =>
  client
    .post<FaultAnalysisResult>("/api/v1/diagnostics/analyze", {
      vehicle_id: vehicleId,
      dtc_codes: dtcCodes,
      signal_snapshot: signalSnapshot,
      include_recommendations: true,
    })
    .then((r) => r.data);

// ---------------------------------------------------------------------------
// Reports
// ---------------------------------------------------------------------------

export const generateReport = (
  vehicleId: string,
  technicianNotes?: string
): Promise<MaintenanceReport> =>
  client
    .post<MaintenanceReport>("/api/v1/reports/generate", {
      vehicle_id: vehicleId,
      include_telemetry_summary: true,
      include_dtc_analysis: true,
      include_recommendations: true,
      technician_notes: technicianNotes,
    })
    .then((r) => r.data);

export const fetchReport = (reportId: string): Promise<MaintenanceReport> =>
  client
    .get<MaintenanceReport>(`/api/v1/reports/${reportId}`)
    .then((r) => r.data);

// ---------------------------------------------------------------------------
// WebSocket URL helper
// ---------------------------------------------------------------------------

export const getWsUrl = (vehicleId: string): string => {
  const wsBase =
    process.env.REACT_APP_WS_URL ||
    BASE_URL.replace(/^http/, "ws");
  return `${wsBase}/ws/telemetry/${vehicleId}`;
};
