/**
 * ReportModal — Full-screen modal showing a generated maintenance report.
 */

import React from "react";
import type { MaintenanceReport, DTCSeverity } from "../types/vehicle";

const SEVERITY_BADGE: Record<DTCSeverity, string> = {
  low: "bg-blue-800 text-blue-200",
  medium: "bg-yellow-800 text-yellow-200",
  high: "bg-orange-800 text-orange-200",
  critical: "bg-red-800 text-red-200",
};

interface Props {
  report: MaintenanceReport | null;
  onClose: () => void;
}

const ReportModal: React.FC<Props> = ({ report, onClose }) => {
  if (!report) return null;

  const handleBackdropClick = (e: React.MouseEvent) => {
    if (e.target === e.currentTarget) onClose();
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto
                 bg-black/80 backdrop-blur-sm p-4"
      onClick={handleBackdropClick}
    >
      <div
        className="bg-autosense-panel border border-autosense-border rounded-2xl
                   max-w-3xl w-full my-8 shadow-2xl"
      >
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-autosense-border">
          <div>
            <h2 className="text-white font-bold text-lg">Maintenance Report</h2>
            <div className="text-xs text-gray-400 mt-0.5 font-mono">
              ID: {report.report_id.split("-")[0]}… ·{" "}
              {new Date(report.generated_at).toLocaleString()}
            </div>
          </div>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-white text-2xl leading-none"
            aria-label="Close"
          >
            ×
          </button>
        </div>

        <div className="p-6 space-y-6">
          {/* Vehicle info */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {[
              ["Vehicle", `${report.vehicle_profile.year} ${report.vehicle_profile.make} ${report.vehicle_profile.model}`],
              ["VIN", report.vehicle_profile.vin.slice(-8) + "…"],
              ["Engine", report.vehicle_profile.engine_code],
              ["Odometer", `${report.vehicle_profile.odometer_km.toLocaleString()} km`],
              ["Health Score", `${report.vehicle_profile.health_score}/100`],
              ["Status", report.vehicle_profile.status.toUpperCase()],
              ["Active DTCs", String(report.active_dtcs.length)],
              ["Next Service", report.next_service_due_km ? `${report.next_service_due_km.toLocaleString()} km` : "—"],
            ].map(([label, value]) => (
              <div
                key={label}
                className="bg-autosense-dark rounded-lg p-3 border border-autosense-border"
              >
                <div className="text-xs text-gray-500 mb-0.5">{label}</div>
                <div className="text-sm text-white font-medium">{value}</div>
              </div>
            ))}
          </div>

          {/* Telemetry summary */}
          <div>
            <h3 className="text-sm font-semibold text-gray-300 mb-2">📊 Telemetry Summary</h3>
            <p className="text-xs text-gray-400 bg-autosense-dark rounded-lg p-3 border border-autosense-border leading-relaxed">
              {report.telemetry_summary}
            </p>
          </div>

          {/* AI Analysis */}
          {report.fault_analysis && (
            <div>
              <h3 className="text-sm font-semibold text-gray-300 mb-2">
                🤗 AI Diagnostic Analysis
                <span className="ml-1 text-xs text-gray-500 font-normal">
                  facebook/bart-large-mnli · facebook/bart-large-cnn
                </span>
              </h3>
              <div className="bg-autosense-dark rounded-lg p-3 border border-autosense-border space-y-3">
                <p className="text-xs text-gray-400 leading-relaxed">
                  {report.fault_analysis.summary}
                </p>
                <div className="flex items-center gap-2">
                  <span className="text-xs text-gray-500">Severity:</span>
                  <span
                    className={`text-xs font-semibold px-2 py-0.5 rounded ${
                      SEVERITY_BADGE[report.fault_analysis.overall_severity]
                    }`}
                  >
                    {report.fault_analysis.overall_severity.toUpperCase()}
                  </span>
                  <span className="text-xs text-gray-400 ml-1">
                    {report.fault_analysis.estimated_repair_urgency}
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Active DTCs */}
          {report.active_dtcs.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold text-gray-300 mb-2">
                🔍 Active Fault Codes
              </h3>
              <div className="space-y-2">
                {report.active_dtcs.map((dtc) => (
                  <div
                    key={dtc.code}
                    className="flex items-start gap-3 bg-autosense-dark rounded-lg p-3
                               border border-autosense-border"
                  >
                    <span className="font-mono text-sm text-autosense-accent font-bold w-16 flex-shrink-0">
                      {dtc.code}
                    </span>
                    <div className="flex-1">
                      <div className="text-xs text-gray-300">{dtc.description}</div>
                      <div className="text-xs text-gray-500 mt-0.5">
                        {dtc.subsystem}
                      </div>
                    </div>
                    <span
                      className={`text-xs px-2 py-0.5 rounded flex-shrink-0 ${
                        SEVERITY_BADGE[dtc.severity]
                      }`}
                    >
                      {dtc.severity}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Recommendations */}
          <div>
            <h3 className="text-sm font-semibold text-gray-300 mb-2">
              ✅ Recommendations
            </h3>
            <ul className="space-y-1.5">
              {report.recommendations.map((rec, i) => (
                <li
                  key={i}
                  className="flex gap-2 text-xs text-gray-400 bg-autosense-dark rounded-lg
                             p-2.5 border border-autosense-border"
                >
                  <span className="text-autosense-accent flex-shrink-0">{i + 1}.</span>
                  <span>{rec}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Footer */}
        <div className="p-6 border-t border-autosense-border flex justify-between items-center">
          <span className="text-xs text-gray-600">
            Generated by AutoSense AI · HuggingFace Transformers
          </span>
          <button
            onClick={onClose}
            className="px-4 py-2 text-sm font-semibold bg-autosense-accent text-white
                       rounded-lg hover:bg-blue-500 transition-colors"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};

export default ReportModal;
