/**
 * API Service
 * ===========
 * REST client for APEX backend endpoints.
 * Token is read from localStorage after OAuth login.
 */

import { Task, WeekSchedule, WeekBlueprint } from "../types";

const BASE_URL = process.env.REACT_APP_API_URL ?? "http://localhost:8000";

/** Read stored JWT from localStorage. */
function getToken(): string {
  return localStorage.getItem("apex_token") ?? "";
}

/** Build authorization headers. */
function authHeaders(): HeadersInit {
  return {
    "Content-Type": "application/json",
    Authorization: `Bearer ${getToken()}`,
  };
}

/** Generic fetch wrapper with error handling. */
async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers: { ...authHeaders(), ...options?.headers },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(error.detail ?? `HTTP ${response.status}`);
  }

  return response.json();
}

// ── Tasks API ────────────────────────────────────────────────────

export async function getTasks(status?: string): Promise<Task[]> {
  const query = status ? `?status=${status}` : "";
  return apiFetch<Task[]>(`/tasks${query}`);
}

export async function createTask(data: Partial<Task>): Promise<Task> {
  return apiFetch<Task>("/tasks", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function updateTaskStatus(
  taskId: string,
  status: Task["status"]
): Promise<void> {
  await apiFetch(`/tasks/${taskId}/status`, {
    method: "PATCH",
    body: JSON.stringify({ status }),
  });
}

// ── Schedule API ─────────────────────────────────────────────────

export async function getCurrentWeek(): Promise<WeekSchedule> {
  return apiFetch<WeekSchedule>("/schedule/week");
}

// ── Simulation API ───────────────────────────────────────────────

export async function getActiveBlueprint(): Promise<WeekBlueprint | null> {
  const data = await apiFetch<WeekBlueprint | { message: string }>(
    "/simulation/blueprints/active"
  );
  return "blueprint_id" in data ? data : null;
}

export async function approveFix(
  blueprintId: string,
  fixId: string,
  approved: boolean
): Promise<void> {
  await apiFetch("/simulation/fixes/approve", {
    method: "POST",
    body: JSON.stringify({ blueprint_id: blueprintId, fix_id: fixId, approved }),
  });
}

// ── Auth ─────────────────────────────────────────────────────────

export function getGoogleLoginUrl(): string {
  return `${BASE_URL}/auth/google`;
}

export function saveToken(token: string): void {
  localStorage.setItem("apex_token", token);
}

export function clearToken(): void {
  localStorage.removeItem("apex_token");
  localStorage.removeItem("apex_user");
}
