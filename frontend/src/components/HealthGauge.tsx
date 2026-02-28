/**
 * HealthGauge — Circular health score indicator.
 */

import React from "react";
import type { VehicleStatus } from "../types/vehicle";

interface Props {
  score: number;
  status: VehicleStatus;
  vehicleName: string;
}

const STATUS_COLORS: Record<VehicleStatus, { stroke: string; text: string; bg: string }> = {
  ok: { stroke: "#22c55e", text: "text-green-400", bg: "bg-green-950/30 border-green-800" },
  warning: { stroke: "#f59e0b", text: "text-yellow-400", bg: "bg-yellow-950/30 border-yellow-800" },
  critical: { stroke: "#ef4444", text: "text-red-400", bg: "bg-red-950/30 border-red-800" },
  offline: { stroke: "#6b7280", text: "text-gray-400", bg: "bg-gray-900 border-gray-700" },
};

const HealthGauge: React.FC<Props> = ({ score, status, vehicleName }) => {
  const colors = STATUS_COLORS[status];
  const circumference = 2 * Math.PI * 40;
  const progress = ((100 - score) / 100) * circumference;

  return (
    <div
      className={`rounded-xl border p-5 flex flex-col items-center gap-2 ${colors.bg}`}
    >
      <div className="text-xs text-gray-400 text-center truncate max-w-full">
        {vehicleName}
      </div>
      <div className="relative">
        <svg width="100" height="100" className="-rotate-90">
          {/* Background track */}
          <circle
            cx="50"
            cy="50"
            r="40"
            fill="none"
            stroke="#2a2d3e"
            strokeWidth="8"
          />
          {/* Progress arc */}
          <circle
            cx="50"
            cy="50"
            r="40"
            fill="none"
            stroke={colors.stroke}
            strokeWidth="8"
            strokeDasharray={circumference}
            strokeDashoffset={progress}
            strokeLinecap="round"
            style={{ transition: "stroke-dashoffset 0.5s ease" }}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className={`text-2xl font-bold font-mono ${colors.text}`}>
            {score}
          </span>
          <span className="text-xs text-gray-500">/ 100</span>
        </div>
      </div>
      <div className={`text-xs font-semibold uppercase tracking-wide ${colors.text}`}>
        {status}
      </div>
    </div>
  );
};

export default HealthGauge;
