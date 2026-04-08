/**
 * Tests — AgentStatusPanel
 */

import React from "react";
import { render, screen } from "@testing-library/react";
import "@testing-library/jest-dom";
import { AgentStatusPanel } from "../components/AgentStatus/AgentStatusPanel";
import { AgentEvent } from "../types";

const makeEvent = (partial: Partial<AgentEvent>): AgentEvent => ({
  event_type: "thinking",
  agent: "orchestrator",
  message: "Thinking...",
  timestamp: new Date().toISOString(),
  ...partial,
});

describe("AgentStatusPanel", () => {
  it("renders nothing when events array is empty", () => {
    const { container } = render(<AgentStatusPanel events={[]} />);
    expect(container.firstChild).toBeNull();
  });

  it("renders one card per unique agent", () => {
    const events: AgentEvent[] = [
      makeEvent({ agent: "orchestrator", event_type: "thinking" }),
      makeEvent({ agent: "sched_agent",  event_type: "tool_call", tool_name: "get_events" }),
    ];
    render(<AgentStatusPanel events={events} />);
    expect(screen.getByLabelText(/orchestrator agent/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/schedule agent/i)).toBeInTheDocument();
  });

  it("shows only latest event per agent when duplicates exist", () => {
    const events: AgentEvent[] = [
      makeEvent({ agent: "task_agent", event_type: "thinking",    message: "First" }),
      makeEvent({ agent: "task_agent", event_type: "tool_result", message: "Second" }),
    ];
    render(<AgentStatusPanel events={events} />);
    // Should only show one task_agent card
    const cards = screen.getAllByRole("status");
    const taskCards = cards.filter((c) => c.getAttribute("aria-label")?.includes("Tasks agent"));
    expect(taskCards).toHaveLength(1);
  });

  it("shows tool name when present", () => {
    const events: AgentEvent[] = [
      makeEvent({ agent: "sched_agent", event_type: "tool_call", tool_name: "get_calendar_events" }),
    ];
    render(<AgentStatusPanel events={events} />);
    expect(screen.getByText("get_calendar_events")).toBeInTheDocument();
  });

  it("has accessible section label", () => {
    const events: AgentEvent[] = [makeEvent({})];
    render(<AgentStatusPanel events={events} />);
    expect(screen.getByRole("region", { name: /agent activity/i })).toBeInTheDocument();
  });
});
