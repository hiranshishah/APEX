/**
 * Agent Status Panel
 * ==================
 * Displays live agent activity in real time as events stream in.
 * Each agent shows as a card with its current state.
 */

import React from "react";
import { AgentEvent, AgentEventType, AgentName } from "../../types";

interface AgentStatusPanelProps {
  events: AgentEvent[];
}

const AGENT_LABELS: Record<AgentName, string> = {
  orchestrator: "Orchestrator",
  sched_agent: "Schedule",
  task_agent: "Tasks",
  intel_agent: "Intelligence",
  proactive_monitor: "Monitor",
  sim_orchestrator: "SimWeek",
  pattern_agent: "Patterns",
  conflict_detector: "Conflicts",
  resolution_agent: "Resolutions",
  retro_agent: "Retrospective",
};

const EVENT_ICONS: Record<AgentEventType, string> = {
  thinking: "🤔",
  tool_call: "🔧",
  tool_result: "✅",
  response: "💬",
  error: "❌",
};

/** Return only the most recent event per agent. */
function getLatestPerAgent(events: AgentEvent[]): AgentEvent[] {
  const map = new Map<AgentName, AgentEvent>();
  events.forEach((e) => map.set(e.agent, e));
  return Array.from(map.values());
}

export const AgentStatusPanel: React.FC<AgentStatusPanelProps> = ({ events }) => {
  const activeAgents = getLatestPerAgent(events);

  if (activeAgents.length === 0) {
    return null;
  }

  return (
    <section
      aria-label="Agent activity"
      className="flex flex-wrap gap-2 p-3 bg-gray-50 rounded-lg border border-gray-200"
    >
      {activeAgents.map((event) => (
        <AgentCard key={event.agent} event={event} />
      ))}
    </section>
  );
};

interface AgentCardProps {
  event: AgentEvent;
}

const AgentCard: React.FC<AgentCardProps> = ({ event }) => {
  const isActive = event.event_type === "thinking" || event.event_type === "tool_call";

  return (
    <article
      role="status"
      aria-label={`${AGENT_LABELS[event.agent]} agent: ${event.message}`}
      className={`
        flex items-center gap-2 px-3 py-1.5 rounded-full text-sm font-medium
        transition-all duration-300
        ${isActive
          ? "bg-blue-100 text-blue-800 ring-2 ring-blue-300 ring-offset-1"
          : "bg-white text-gray-700 border border-gray-200"
        }
      `}
    >
      {/* Pulsing dot for active agents */}
      {isActive && (
        <span
          aria-hidden="true"
          className="w-2 h-2 rounded-full bg-blue-500 animate-pulse"
        />
      )}

      <span aria-hidden="true">{EVENT_ICONS[event.event_type]}</span>
      <span>{AGENT_LABELS[event.agent]}</span>

      {event.tool_name && (
        <span className="text-xs text-gray-500">→ {event.tool_name}</span>
      )}
    </article>
  );
};
