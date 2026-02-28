/**
 * Dashboard — Main application view.
 *
 * Orchestrates vehicle selection, real-time telemetry, fault code panel,
 * AI insight feed, and report generation.
 */

import React, { useState, useEffect, useCallback } from "react";
import type { VehicleProfile, DTCCode, FaultAnalysisResult, MaintenanceReport } from "../types/vehicle";
import { fetchVehicles, decodeDTC, analyzeFaults, generateReport } from "../services/api";
import { useVehicleTelemetry } from "../hooks/useVehicleTelemetry";
import VehicleSelector from "./VehicleSelector";
import TelemetryPanel from "./TelemetryPanel";
import FaultCodePanel from "./FaultCodePanel";
import AIInsightPanel from "./AIInsightPanel";
import HealthGauge from "./HealthGauge";
import ReportModal from "./ReportModal";

// Demo DTC codes per vehicle
const DEMO_DTCS: Record<string, string[]> = {
  "VIN-DE-001": ["P0128"],
  "VIN-DE-002": ["P0420", "P0171"],
  "VIN-DE-003": [],
};

const Dashboard: React.FC = () => {
  const [vehicles, setVehicles] = useState<VehicleProfile[]>([]);
  const [selectedId, setSelectedId] = useState<string>("VIN-DE-001");
  const [dtcs, setDtcs] = useState<DTCCode[]>([]);
  const [faultAnalysis, setFaultAnalysis] = useState<FaultAnalysisResult | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [report, setReport] = useState<MaintenanceReport | null>(null);
  const [isGeneratingReport, setIsGeneratingReport] = useState(false);
  const [showReport, setShowReport] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const { frame, history, connectionState } = useVehicleTelemetry(selectedId);

  // Load vehicles on mount
  useEffect(() => {
    fetchVehicles()
      .then(setVehicles)
      .catch(() => {
        // Use static fallback when backend is not running
        setVehicles([
          { vehicle_id: "VIN-DE-001", vin: "WPOZZZ99ZTS392124", make: "Porsche", model: "911 Carrera S", year: 2023, engine_code: "MA1.01", fuel_type: "gasoline", odometer_km: 12450, status: "ok", active_dtc_count: 1, health_score: 85 },
          { vehicle_id: "VIN-DE-002", vin: "WDD2050421R123456", make: "Mercedes-Benz", model: "E 400 d", year: 2022, engine_code: "OM656", fuel_type: "diesel", odometer_km: 34210, status: "warning", active_dtc_count: 2, health_score: 68 },
          { vehicle_id: "VIN-DE-003", vin: "WAUZZZ4G8EN012345", make: "Audi", model: "A6 45 TFSI", year: 2021, engine_code: "DECA", fuel_type: "gasoline", odometer_km: 58900, status: "ok", active_dtc_count: 0, health_score: 95 },
        ]);
      });
  }, []);

  // Load DTCs when vehicle changes
  useEffect(() => {
    const codes = DEMO_DTCS[selectedId] || [];
    if (codes.length === 0) {
      setDtcs([]);
      setFaultAnalysis(null);
      return;
    }
    Promise.all(codes.map((c) => decodeDTC(c)))
      .then(setDtcs)
      .catch(() => setDtcs([]));
    setFaultAnalysis(null);
  }, [selectedId]);

  const handleAnalyze = useCallback(async () => {
    const codes = DEMO_DTCS[selectedId] || [];
    if (codes.length === 0) return;
    setIsAnalyzing(true);
    setError(null);
    try {
      const result = await analyzeFaults(selectedId, codes,
        frame ? (frame.signals as unknown as Record<string, number>) : undefined);
      setFaultAnalysis(result);
    } catch {
      setError("AI analysis failed. Ensure the backend is running.");
    } finally {
      setIsAnalyzing(false);
    }
  }, [selectedId, frame]);

  const handleGenerateReport = useCallback(async () => {
    setIsGeneratingReport(true);
    setError(null);
    try {
      const r = await generateReport(selectedId);
      setReport(r);
      setShowReport(true);
    } catch {
      setError("Report generation failed. Ensure the backend is running.");
    } finally {
      setIsGeneratingReport(false);
    }
  }, [selectedId]);

  const selectedVehicle = vehicles.find((v) => v.vehicle_id === selectedId);

  const CONNECTION_BADGE: Record<string, string> = {
    connected: "bg-green-900 text-green-300 border-green-700",
    connecting: "bg-yellow-900 text-yellow-300 border-yellow-700",
    disconnected: "bg-gray-800 text-gray-400 border-gray-600",
    error: "bg-red-900 text-red-300 border-red-700",
  };

  return (
    <div className="min-h-screen bg-autosense-dark text-white">
      {/* Top nav */}
      <nav className="border-b border-autosense-border bg-autosense-panel/80 backdrop-blur sticky top-0 z-10">
        <div className="max-w-screen-2xl mx-auto px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-xl font-bold text-white tracking-tight">
              🚗 AutoSense AI
            </span>
            <span className="hidden md:inline text-xs text-gray-500 border border-autosense-border rounded px-2 py-0.5">
              Automotive Diagnostics Platform
            </span>
          </div>
          <div className="flex items-center gap-3">
            <span
              className={`text-xs font-semibold px-2.5 py-1 rounded-full border ${
                CONNECTION_BADGE[connectionState] ?? ""
              }`}
            >
              WS: {connectionState}
            </span>
            <button
              onClick={handleGenerateReport}
              disabled={isGeneratingReport}
              className="px-3 py-1.5 text-xs font-semibold rounded-lg bg-white/10 hover:bg-white/20
                         border border-white/20 text-white disabled:opacity-40 transition-colors"
            >
              {isGeneratingReport ? "Generating…" : "📄 Generate Report"}
            </button>
          </div>
        </div>
      </nav>

      <div className="max-w-screen-2xl mx-auto px-4 py-6 space-y-6">
        {/* Error banner */}
        {error && (
          <div className="rounded-lg bg-red-950 border border-red-800 p-3 text-sm text-red-300 flex items-center gap-2">
            <span>⚠️</span>
            <span>{error}</span>
            <button onClick={() => setError(null)} className="ml-auto text-red-400 hover:text-white">×</button>
          </div>
        )}

        {/* Vehicle selector */}
        <VehicleSelector
          vehicles={vehicles}
          selectedId={selectedId}
          onSelect={(id) => setSelectedId(id)}
        />

        {/* Health gauges row */}
        {vehicles.length > 0 && (
          <div className="grid grid-cols-3 md:grid-cols-3 gap-3">
            {vehicles.map((v) => (
              <HealthGauge
                key={v.vehicle_id}
                score={
                  v.vehicle_id === selectedId && frame
                    ? frame.health_score
                    : v.health_score
                }
                status={
                  v.vehicle_id === selectedId && frame
                    ? frame.status
                    : v.status
                }
                vehicleName={`${v.year} ${v.make} ${v.model}`}
              />
            ))}
          </div>
        )}

        {/* Main grid: telemetry + side panels */}
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
          {/* Telemetry chart — takes 2/3 width on xl */}
          <div className="xl:col-span-2">
            <TelemetryPanel
              history={history}
              anomalyFlags={frame?.anomaly_flags ?? []}
            />
          </div>

          {/* Side panels */}
          <div className="space-y-4">
            <AIInsightPanel
              faultAnalysis={faultAnalysis}
              latestFrame={frame}
            />
          </div>
        </div>

        {/* Fault code panel — full width */}
        <FaultCodePanel
          dtcs={dtcs}
          classifications={faultAnalysis?.classifications ?? []}
          onAnalyze={handleAnalyze}
          isAnalyzing={isAnalyzing}
        />

        {/* Footer */}
        <footer className="text-center text-xs text-gray-600 pb-4 space-y-1">
          <div>
            AutoSense AI · ISO 11898 CAN Bus · SAE J1979 OBD-II · ISO 14229 UDS ·
            HuggingFace Transformers
          </div>
          <div>
            Models: facebook/bart-large-mnli · facebook/bart-large-cnn ·
            microsoft/phi-2 · sentence-transformers/all-MiniLM-L6-v2
          </div>
        </footer>
      </div>

      {/* Report modal */}
      {showReport && (
        <ReportModal report={report} onClose={() => setShowReport(false)} />
      )}
    </div>
  );
};

export default Dashboard;
