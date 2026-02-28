/**
 * VehicleSelector — Tab bar for switching between monitored vehicles.
 */

import React from "react";
import type { VehicleProfile, VehicleStatus } from "../types/vehicle";

const STATUS_INDICATOR: Record<VehicleStatus, string> = {
  ok: "bg-green-500",
  warning: "bg-yellow-500",
  critical: "bg-red-500 animate-pulse",
  offline: "bg-gray-500",
};

interface Props {
  vehicles: VehicleProfile[];
  selectedId: string;
  onSelect: (id: string) => void;
}

const VehicleSelector: React.FC<Props> = ({ vehicles, selectedId, onSelect }) => {
  return (
    <div className="flex gap-2 flex-wrap">
      {vehicles.map((v) => (
        <button
          key={v.vehicle_id}
          onClick={() => onSelect(v.vehicle_id)}
          className={`flex items-center gap-2.5 px-4 py-2 rounded-lg text-sm font-medium transition-all
            border ${
              selectedId === v.vehicle_id
                ? "bg-autosense-accent border-autosense-accent text-white shadow-lg shadow-blue-900/30"
                : "bg-autosense-panel border-autosense-border text-gray-300 hover:border-gray-500"
            }`}
        >
          <span
            className={`inline-block w-2 h-2 rounded-full ${STATUS_INDICATOR[v.status]}`}
          />
          <span>
            {v.year} {v.make} {v.model}
          </span>
          <span className="text-xs opacity-60">{v.health_score}%</span>
        </button>
      ))}
    </div>
  );
};

export default VehicleSelector;
