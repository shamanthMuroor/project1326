/**
 * AIInsightPanel — Displays AI-generated diagnostic insights and anomaly feed.
 */

import React from "react";
import type { FaultAnalysisResult, TelemetryFrame } from "../types/vehicle";

interface Props {
  faultAnalysis: FaultAnalysisResult | null;
  latestFrame: TelemetryFrame | null;
}

const URGENCY_COLOR: Record<string, string> = {
  "Schedule at next regular service interval": "text-blue-400",
  "Schedule service within 2 weeks": "text-yellow-400",
  "Schedule service within 3 days": "text-orange-400",
  "Immediate service required — do not drive": "text-red-400",
};

const AIInsightPanel: React.FC<Props> = ({ faultAnalysis, latestFrame }) => {
  return (
    <div className="bg-autosense-panel rounded-xl border border-autosense-border p-4 space-y-4">
      <h2 className="text-white font-semibold text-sm uppercase tracking-widest">
        🤖 AI Insights
        <span className="ml-2 text-xs text-gray-400 normal-case tracking-normal font-normal">
          HuggingFace · facebook/bart-large-mnli
        </span>
      </h2>

      {/* Anomaly feed */}
      {latestFrame && latestFrame.anomaly_flags.length > 0 && (
        <div className="rounded-lg border border-red-800 bg-red-950/20 p-3">
          <div className="text-xs font-semibold text-red-400 mb-2">
            ⚠️ Anomaly Detection Alert
          </div>
          <div className="space-y-1">
            {latestFrame.anomaly_flags.map((flag) => {
              const score = latestFrame.anomaly_scores[flag];
              return (
                <div key={flag} className="flex items-center gap-2 text-xs">
                  <span className="text-red-500">●</span>
                  <span className="text-gray-300 font-mono">{flag}</span>
                  <span className="text-gray-500">
                    {score === Infinity
                      ? "BOUND VIOLATION"
                      : `z=${score?.toFixed(2)}`}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* No anomalies */}
      {latestFrame && latestFrame.anomaly_flags.length === 0 && (
        <div className="rounded-lg border border-green-800 bg-green-950/20 p-3">
          <div className="text-xs text-green-400 font-semibold">
            ✅ All signals within normal parameters
          </div>
          <div className="text-xs text-gray-500 mt-0.5">
            Z-score anomaly detection · rolling window 50 samples
          </div>
        </div>
      )}

      {/* AI fault analysis */}
      {faultAnalysis ? (
        <div className="space-y-3">
          <div>
            <div className="text-xs font-semibold text-gray-300 mb-1">
              🔬 Diagnostic Summary
              <span className="ml-1 text-gray-500 font-normal">(bart-large-cnn summarization)</span>
            </div>
            <p className="text-xs text-gray-400 leading-relaxed">
              {faultAnalysis.summary}
            </p>
          </div>

          <div>
            <div className="text-xs font-semibold text-gray-300 mb-1">
              ⏱ Repair Urgency
            </div>
            <p
              className={`text-xs font-semibold ${
                URGENCY_COLOR[faultAnalysis.estimated_repair_urgency] ?? "text-gray-400"
              }`}
            >
              {faultAnalysis.estimated_repair_urgency}
            </p>
          </div>

          <div>
            <div className="text-xs font-semibold text-gray-300 mb-1">
              🎯 Zero-Shot Classifications
            </div>
            <div className="space-y-1">
              {faultAnalysis.classifications.map((cls) => (
                <div key={cls.code} className="flex items-center gap-2 text-xs">
                  <span className="font-mono text-autosense-accent w-14">
                    {cls.code}
                  </span>
                  <span className="text-gray-300">{cls.subsystem}</span>
                  <span className="text-gray-500 ml-auto">
                    {(cls.confidence * 100).toFixed(0)}% conf
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : (
        <div className="text-xs text-gray-500 italic">
          Click "AI Analyze" on the Fault Codes panel to run HuggingFace inference.
        </div>
      )}
    </div>
  );
};

export default AIInsightPanel;
