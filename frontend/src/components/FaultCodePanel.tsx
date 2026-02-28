/**
 * FaultCodePanel — Displays active DTC codes with AI classification results.
 *
 * Shows subsystem classification confidence from HuggingFace
 * zero-shot-classification (facebook/bart-large-mnli).
 */

import React, { useState } from "react";
import type { DTCCode, ZeroShotClassification, DTCSeverity, SubSystem } from "../types/vehicle";

const SEVERITY_STYLES: Record<DTCSeverity, string> = {
  low: "bg-blue-900/40 text-blue-300 border-blue-700",
  medium: "bg-yellow-900/40 text-yellow-300 border-yellow-700",
  high: "bg-orange-900/40 text-orange-300 border-orange-700",
  critical: "bg-red-900/40 text-red-300 border-red-700",
};

const SUBSYSTEM_ICONS: Record<SubSystem, string> = {
  Engine: "⚙️",
  Transmission: "🔄",
  Chassis: "🚗",
  Electrical: "⚡",
  ADAS: "🎯",
  Emissions: "💨",
  Unknown: "❓",
};

interface Props {
  dtcs: DTCCode[];
  classifications: ZeroShotClassification[];
  onAnalyze: () => void;
  isAnalyzing: boolean;
}

const FaultCodePanel: React.FC<Props> = ({
  dtcs,
  classifications,
  onAnalyze,
  isAnalyzing,
}) => {
  const [expandedCode, setExpandedCode] = useState<string | null>(null);

  const getClassification = (code: string) =>
    classifications.find((c) => c.code === code);

  return (
    <div className="bg-autosense-panel rounded-xl border border-autosense-border p-4">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-white font-semibold text-sm uppercase tracking-widest">
          🔍 Active Fault Codes (DTC)
          <span className="ml-2 text-xs text-gray-400 normal-case tracking-normal font-normal">
            ISO 14229 · SAE J2012
          </span>
        </h2>
        <button
          onClick={onAnalyze}
          disabled={isAnalyzing || dtcs.length === 0}
          className="px-3 py-1.5 text-xs font-semibold rounded-lg bg-autosense-accent text-white
                     disabled:opacity-40 disabled:cursor-not-allowed hover:bg-blue-500 transition-colors"
        >
          {isAnalyzing ? "🤖 Analyzing…" : "🤗 AI Analyze"}
        </button>
      </div>

      {dtcs.length === 0 ? (
        <div className="text-center py-8 text-gray-500">
          <div className="text-3xl mb-2">✅</div>
          <div className="text-sm">No active fault codes</div>
          <div className="text-xs mt-1">All systems nominal</div>
        </div>
      ) : (
        <div className="space-y-2">
          {dtcs.map((dtc) => {
            const cls = getClassification(dtc.code);
            const isExpanded = expandedCode === dtc.code;

            return (
              <div
                key={dtc.code}
                className={`rounded-lg border p-3 cursor-pointer transition-colors ${
                  SEVERITY_STYLES[dtc.severity]
                }`}
                onClick={() =>
                  setExpandedCode(isExpanded ? null : dtc.code)
                }
              >
                <div className="flex items-center gap-3">
                  <span className="font-mono text-sm font-bold w-16">
                    {dtc.code}
                  </span>
                  <span className="flex-1 text-xs">{dtc.description}</span>
                  <span className="text-xs uppercase px-2 py-0.5 rounded-full border border-current">
                    {dtc.severity}
                  </span>
                  {cls && (
                    <span className="text-sm" title={cls.subsystem}>
                      {SUBSYSTEM_ICONS[cls.subsystem]}
                    </span>
                  )}
                  <span className="text-gray-500 text-xs">{isExpanded ? "▲" : "▼"}</span>
                </div>

                {isExpanded && (
                  <div className="mt-3 pt-3 border-t border-current/20 space-y-3">
                    {/* AI Classification */}
                    {cls && (
                      <div>
                        <div className="text-xs font-semibold mb-2 text-gray-300">
                          🤗 HuggingFace Zero-Shot Classification
                        </div>
                        <div className="space-y-1">
                          {Object.entries(cls.all_scores)
                            .sort((a, b) => b[1] - a[1])
                            .slice(0, 5)
                            .map(([label, score]) => (
                              <div key={label} className="flex items-center gap-2">
                                <span className="text-xs w-20 text-gray-400">
                                  {SUBSYSTEM_ICONS[label as SubSystem]} {label}
                                </span>
                                <div className="flex-1 h-1.5 bg-gray-700 rounded-full overflow-hidden">
                                  <div
                                    className="h-full rounded-full bg-current"
                                    style={{ width: `${score * 100}%` }}
                                  />
                                </div>
                                <span className="text-xs text-gray-400 w-10 text-right">
                                  {(score * 100).toFixed(0)}%
                                </span>
                              </div>
                            ))}
                        </div>
                      </div>
                    )}

                    {/* Possible causes */}
                    {dtc.possible_causes.length > 0 && (
                      <div>
                        <div className="text-xs font-semibold text-gray-300 mb-1">
                          Possible Causes
                        </div>
                        <ul className="text-xs text-gray-400 space-y-0.5">
                          {dtc.possible_causes.map((cause, i) => (
                            <li key={i} className="flex gap-1.5">
                              <span>•</span>
                              <span>{cause}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {/* Recommended actions */}
                    {dtc.recommended_actions.length > 0 && (
                      <div>
                        <div className="text-xs font-semibold text-gray-300 mb-1">
                          Recommended Actions
                        </div>
                        <ol className="text-xs text-gray-400 space-y-0.5">
                          {dtc.recommended_actions.map((action, i) => (
                            <li key={i} className="flex gap-1.5">
                              <span className="text-gray-600">{i + 1}.</span>
                              <span>{action}</span>
                            </li>
                          ))}
                        </ol>
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default FaultCodePanel;
