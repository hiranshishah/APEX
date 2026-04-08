/**
 * Blueprint View
 * ==============
 * Displays the active SimWeek blueprint: conflicts, proposed fixes,
 * and allows the user to approve or reject each fix.
 */

import React, { useEffect, useState } from "react";
import { WeekBlueprint, ProposedFix, ScheduleConflict } from "../../types";
import { getActiveBlueprint, approveFix } from "../../services/api";

const SEVERITY_STYLES = {
  low:    "bg-yellow-50 border-yellow-200 text-yellow-800",
  medium: "bg-orange-50 border-orange-200 text-orange-800",
  high:   "bg-red-50 border-red-200 text-red-800",
};

const STATUS_BADGE = {
  simulating: "bg-blue-100 text-blue-800",
  active:     "bg-green-100 text-green-800",
  deviated:   "bg-orange-100 text-orange-800",
  completed:  "bg-gray-100 text-gray-700",
  archived:   "bg-gray-100 text-gray-500",
};

export const BlueprintView: React.FC = () => {
  const [blueprint, setBlueprint] = useState<WeekBlueprint | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getActiveBlueprint()
      .then(setBlueprint)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const handleApprove = async (fixId: string, approved: boolean) => {
    if (!blueprint) return;
    try {
      await approveFix(blueprint.blueprint_id, fixId, approved);
      setBlueprint((prev) =>
        prev
          ? {
              ...prev,
              proposed_fixes: prev.proposed_fixes.map((f) =>
                f.fix_id === fixId ? { ...f, approved } : f
              ),
            }
          : null
      );
    } catch (e: any) {
      setError(e.message);
    }
  };

  if (loading) {
    return (
      <div role="status" aria-label="Loading blueprint" className="p-6 text-center text-gray-400">
        <div className="w-6 h-6 border-2 border-blue-500 border-t-transparent rounded-full animate-spin mx-auto mb-2" aria-hidden="true" />
        Loading blueprint...
      </div>
    );
  }

  if (!blueprint) {
    return (
      <section className="p-6 text-center text-gray-500">
        <p className="text-3xl mb-2" aria-hidden="true">📅</p>
        <p className="font-medium">No active blueprint</p>
        <p className="text-sm mt-1">Say "simulate my week" in the chat to get started.</p>
      </section>
    );
  }

  const weekStart = new Date(blueprint.week_start).toLocaleDateString("en-US", { month: "short", day: "numeric" });
  const weekEnd = new Date(blueprint.week_end).toLocaleDateString("en-US", { month: "short", day: "numeric" });

  return (
    <article className="p-4 space-y-4" aria-label="Week blueprint">
      {/* Header */}
      <header className="flex items-center justify-between">
        <div>
          <h2 className="font-semibold text-gray-900">Week Blueprint</h2>
          <p className="text-xs text-gray-500">{weekStart} – {weekEnd}</p>
        </div>
        <span
          className={`text-xs font-medium px-2 py-0.5 rounded-full ${STATUS_BADGE[blueprint.status]}`}
          aria-label={`Status: ${blueprint.status}`}
        >
          {blueprint.status}
        </span>
      </header>

      {/* Stats row */}
      <dl className="grid grid-cols-3 gap-2">
        <StatCard label="Conflicts" value={blueprint.conflicts_found.length} color="red" />
        <StatCard label="Fixes" value={blueprint.proposed_fixes.length} color="blue" />
        <StatCard label="Deviations" value={blueprint.deviations_detected} color="orange" />
      </dl>

      {/* Conflicts */}
      {blueprint.conflicts_found.length > 0 && (
        <section aria-label="Detected conflicts">
          <h3 className="text-sm font-medium text-gray-700 mb-2">Conflicts Detected</h3>
          <ul className="space-y-2" role="list">
            {blueprint.conflicts_found.map((conflict) => (
              <ConflictCard key={conflict.conflict_id} conflict={conflict} />
            ))}
          </ul>
        </section>
      )}

      {/* Proposed fixes */}
      {blueprint.proposed_fixes.length > 0 && (
        <section aria-label="Proposed fixes">
          <h3 className="text-sm font-medium text-gray-700 mb-2">Proposed Fixes</h3>
          <ul className="space-y-2" role="list">
            {blueprint.proposed_fixes.map((fix) => (
              <FixCard key={fix.fix_id} fix={fix} onDecide={handleApprove} />
            ))}
          </ul>
        </section>
      )}

      {/* Retrospective insights */}
      {blueprint.retro_insights.length > 0 && (
        <section aria-label="Retrospective insights">
          <h3 className="text-sm font-medium text-gray-700 mb-2">Insights from This Week</h3>
          <ul className="space-y-1" role="list">
            {blueprint.retro_insights.map((insight, i) => (
              <li key={i} className="text-sm text-gray-600 flex gap-2">
                <span aria-hidden="true">💡</span>
                <span>{insight}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </article>
  );
};

// ── Sub-components ───────────────────────────────────────────────

const StatCard: React.FC<{ label: string; value: number; color: string }> = ({ label, value, color }) => (
  <div className="bg-gray-50 rounded-lg p-2 text-center">
    <dt className="text-xs text-gray-500">{label}</dt>
    <dd className={`text-xl font-bold text-${color}-600`} aria-label={`${value} ${label.toLowerCase()}`}>
      {value}
    </dd>
  </div>
);

const ConflictCard: React.FC<{ conflict: ScheduleConflict }> = ({ conflict }) => (
  <li
    className={`text-sm p-2.5 rounded-lg border ${SEVERITY_STYLES[conflict.severity]}`}
    role="listitem"
  >
    <div className="flex items-start gap-2">
      <span aria-label={`Severity: ${conflict.severity}`}>
        {conflict.severity === "high" ? "🔴" : conflict.severity === "medium" ? "🟡" : "🟢"}
      </span>
      <div>
        <p className="font-medium">{conflict.description}</p>
        {conflict.suggested_fix && (
          <p className="text-xs mt-0.5 opacity-80">💡 {conflict.suggested_fix}</p>
        )}
      </div>
    </div>
  </li>
);

const FixCard: React.FC<{
  fix: ProposedFix;
  onDecide: (fixId: string, approved: boolean) => void;
}> = ({ fix, onDecide }) => (
  <li className="bg-white border border-gray-200 rounded-lg p-3" role="listitem">
    <p className="text-sm text-gray-800 mb-2">{fix.description}</p>
    <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full mr-2">
      {fix.action_type.replace("_", " ")}
    </span>

    {fix.approved === undefined || fix.approved === null ? (
      <div className="flex gap-2 mt-2" role="group" aria-label={`Approve or reject: ${fix.description}`}>
        <button
          onClick={() => onDecide(fix.fix_id, true)}
          className="text-xs px-3 py-1 bg-green-600 text-white rounded-full hover:bg-green-700
                     focus:outline-none focus:ring-2 focus:ring-green-500 focus:ring-offset-1"
          aria-label={`Approve fix: ${fix.description}`}
        >
          ✓ Apply
        </button>
        <button
          onClick={() => onDecide(fix.fix_id, false)}
          className="text-xs px-3 py-1 bg-gray-200 text-gray-700 rounded-full hover:bg-gray-300
                     focus:outline-none focus:ring-2 focus:ring-gray-400 focus:ring-offset-1"
          aria-label={`Reject fix: ${fix.description}`}
        >
          ✗ Skip
        </button>
      </div>
    ) : (
      <span
        className={`text-xs font-medium mt-1 inline-block ${fix.approved ? "text-green-700" : "text-gray-500"}`}
        aria-label={fix.approved ? "Fix approved" : "Fix rejected"}
      >
        {fix.approved ? "✓ Applied" : "✗ Skipped"}
      </span>
    )}
  </li>
);
