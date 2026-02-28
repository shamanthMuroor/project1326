/**
 * TelemetryPanel — Real-time signal chart using Recharts.
 *
 * Displays a configurable set of automotive signals as line charts
 * with colour-coded anomaly highlighting.
 */

import React, { useMemo } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from "recharts";
import type { TelemetryFrame } from "../types/vehicle";

interface SignalConfig {
  key: keyof TelemetryFrame["signals"];
  label: string;
  unit: string;
  color: string;
  yDomain?: [number, number];
  warningThreshold?: number;
}

const SIGNAL_CONFIGS: SignalConfig[] = [
  { key: "engine_rpm", label: "Engine RPM", unit: "rpm", color: "#4f8ef7", yDomain: [0, 8000], warningThreshold: 6500 },
  { key: "coolant_temp_c", label: "Coolant Temp", unit: "°C", color: "#f87171", yDomain: [0, 140], warningThreshold: 115 },
  { key: "battery_voltage_v", label: "Battery Voltage", unit: "V", color: "#facc15", yDomain: [10, 16], warningThreshold: 12 },
  { key: "throttle_pct", label: "Throttle", unit: "%", color: "#34d399", yDomain: [0, 100] },
  { key: "lambda_sensor_v", label: "Lambda Sensor", unit: "V", color: "#a78bfa", yDomain: [0, 1.3] },
  { key: "boost_pressure_kpa", label: "Boost Pressure", unit: "kPa", color: "#fb923c", yDomain: [80, 320] },
];

interface Props {
  history: TelemetryFrame[];
  anomalyFlags: string[];
  selectedSignals?: Array<keyof TelemetryFrame["signals"]>;
}

const TelemetryPanel: React.FC<Props> = ({
  history,
  anomalyFlags,
  selectedSignals,
}) => {
  const chartData = useMemo(
    () =>
      history.map((f) => ({
        t: new Date(f.timestamp).toLocaleTimeString("en-GB", {
          hour12: false,
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
        }),
        ...f.signals,
      })),
    [history]
  );

  const visibleConfigs = SIGNAL_CONFIGS.filter(
    (c) => !selectedSignals || selectedSignals.includes(c.key)
  );

  return (
    <div className="bg-autosense-panel rounded-xl border border-autosense-border p-4">
      <h2 className="text-white font-semibold text-sm uppercase tracking-widest mb-4">
        📡 Live CAN Bus Telemetry
        <span className="ml-2 text-xs text-gray-400 normal-case tracking-normal font-normal">
          ISO 11898 · SAE J1979 OBD-II · {history.length} frames
        </span>
      </h2>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {visibleConfigs.map((cfg) => {
          const isAnomalous = anomalyFlags.includes(cfg.key);
          return (
            <div
              key={cfg.key}
              className={`rounded-lg p-3 border transition-colors ${
                isAnomalous
                  ? "border-red-500 bg-red-950/30"
                  : "border-autosense-border bg-autosense-dark/50"
              }`}
            >
              <div className="flex items-center justify-between mb-2">
                <span
                  className="text-xs font-semibold uppercase tracking-wide"
                  style={{ color: cfg.color }}
                >
                  {cfg.label}
                </span>
                {isAnomalous && (
                  <span className="text-xs text-red-400 font-mono">⚠ ANOMALY</span>
                )}
                <span className="text-xs text-gray-500">{cfg.unit}</span>
              </div>
              <ResponsiveContainer width="100%" height={80}>
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="2 4" stroke="#2a2d3e" />
                  <XAxis dataKey="t" hide />
                  <YAxis
                    domain={cfg.yDomain ?? ["auto", "auto"]}
                    hide
                    width={0}
                  />
                  <Tooltip
                    contentStyle={{
                      background: "#1a1d2e",
                      border: "1px solid #2a2d3e",
                      borderRadius: "6px",
                      color: "#fff",
                      fontSize: "11px",
                    }}
                    formatter={(val: number) => [`${val.toFixed(2)} ${cfg.unit}`, cfg.label]}
                  />
                  {cfg.warningThreshold && (
                    <ReferenceLine
                      y={cfg.warningThreshold}
                      stroke="#f59e0b"
                      strokeDasharray="3 3"
                      strokeWidth={1}
                    />
                  )}
                  <Line
                    type="monotone"
                    dataKey={cfg.key}
                    stroke={isAnomalous ? "#ef4444" : cfg.color}
                    strokeWidth={1.5}
                    dot={false}
                    isAnimationActive={false}
                  />
                </LineChart>
              </ResponsiveContainer>
              {/* Latest value */}
              <div className="mt-1 text-right">
                <span
                  className="font-mono text-sm font-semibold"
                  style={{ color: isAnomalous ? "#f87171" : cfg.color }}
                >
                  {chartData.length > 0
                    ? Number(chartData[chartData.length - 1][cfg.key]).toFixed(1)
                    : "--"}{" "}
                  <span className="text-xs text-gray-500">{cfg.unit}</span>
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default TelemetryPanel;
