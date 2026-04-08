// ── Agent Types ──────────────────────────────────────────────────

export type AgentName =
  | "orchestrator"
  | "sched_agent"
  | "task_agent"
  | "intel_agent"
  | "proactive_monitor"
  | "sim_orchestrator"
  | "pattern_agent"
  | "conflict_detector"
  | "resolution_agent"
  | "retro_agent";

export type AgentEventType =
  | "thinking"
  | "tool_call"
  | "tool_result"
  | "response"
  | "error";

export interface AgentEvent {
  event_type: AgentEventType;
  agent: AgentName;
  message: string;
  tool_name?: string;
  tool_args?: Record<string, unknown>;
  timestamp: string;
}

// ── Chat Types ───────────────────────────────────────────────────

export type MessageRole = "user" | "assistant";

export interface ChatMessage {
  id: string;
  role: MessageRole;
  content: string;
  timestamp: Date;
  events?: AgentEvent[];   // agent events that produced this message
}

// ── Task Types ───────────────────────────────────────────────────

export type TaskPriority = "low" | "medium" | "high" | "urgent";
export type TaskStatus = "pending" | "in_progress" | "done" | "deferred";

export interface Task {
  task_id: string;
  title: string;
  description: string;
  priority: TaskPriority;
  status: TaskStatus;
  due_date?: string;
  estimated_minutes: number;
  tags: string[];
  roi_score: number;
}

// ── Schedule Types ───────────────────────────────────────────────

export interface CalendarEvent {
  event_id: string;
  title: string;
  start: string;
  end: string;
  location?: string;
  description?: string;
  attendees: string[];
  is_all_day: boolean;
}

export interface FreeBlock {
  start: string;
  end: string;
  minutes: number;
}

export interface WeekSchedule {
  week_start: string;
  week_end: string;
  events: CalendarEvent[];
  total_meeting_hours: number;
  free_blocks: FreeBlock[];
}

// ── Blueprint Types ──────────────────────────────────────────────

export type BlueprintStatus =
  | "simulating"
  | "active"
  | "deviated"
  | "completed"
  | "archived";

export interface ScheduleConflict {
  conflict_id: string;
  description: string;
  severity: "low" | "medium" | "high";
  affected_events: string[];
  suggested_fix?: string;
}

export interface ProposedFix {
  fix_id: string;
  conflict_id: string;
  description: string;
  action_type: "reschedule" | "create_task" | "block_time" | "notify";
  approved?: boolean;
}

export interface WeekBlueprint {
  blueprint_id: string;
  user_id: string;
  week_start: string;
  week_end: string;
  status: BlueprintStatus;
  conflicts_found: ScheduleConflict[];
  proposed_fixes: ProposedFix[];
  deviations_detected: number;
  retro_insights: string[];
}

// ── Auth Types ───────────────────────────────────────────────────

export interface User {
  user_id: string;
  email: string;
  name: string;
  picture?: string;
  access_token: string;
}
