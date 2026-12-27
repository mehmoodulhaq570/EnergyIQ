import { API_URL } from "./config";
import { getAccessToken } from "./supabase";
import type {
  AdvisorChatResponse,
  AdvisorContext,
  AnalysisRequest,
  AnalysisResponse,
  AnalysisSummary,
  Appliance,
  Disco,
  HealthResponse,
  Location,
} from "./types";

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
  }
}

function describe(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((d) => {
        const item = d as { msg?: string; loc?: (string | number)[] };
        const field = item.loc?.filter((p) => p !== "body").join(".");
        const msg = (item.msg ?? "Invalid value").replace(/^Value error, /, "");
        return field ? `${field}: ${msg}` : msg;
      })
      .join("; ");
  }
  return "Something went wrong";
}

async function request<T>(path: string, init: RequestInit = {}, auth = true): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body) headers.set("Content-Type", "application/json");
  if (auth) {
    const token = await getAccessToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
  }
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...init, headers, cache: "no-store" });
  } catch {
    throw new ApiError("Can't reach the EnergyIQ server. Check your connection and try again.", 0);
  }
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new ApiError(describe((data as { detail?: unknown }).detail), response.status);
  return data as T;
}

export const api = {
  health: () => request<HealthResponse>("/api/v1/health", {}, false),
  locations: () => request<Location[]>("/api/v1/locations", {}, false),
  appliances: () => request<Appliance[]>("/api/v1/appliances", {}, false),
  discos: () => request<Disco[]>("/api/v1/discos", {}, false),
  analyze: (body: AnalysisRequest) =>
    request<AnalysisResponse>("/api/v1/analysis", { method: "POST", body: JSON.stringify(body) }),
  listAnalyses: () => request<AnalysisSummary[]>("/api/v1/analyses"),
  getAnalysis: (id: string) => request<AnalysisResponse>(`/api/v1/analyses/${encodeURIComponent(id)}`),
  deleteAnalysis: (id: string) =>
    request<void>(`/api/v1/analyses/${encodeURIComponent(id)}`, { method: "DELETE" }),
  share: (id: string) =>
    request<{ share_token: string }>(`/api/v1/analyses/${encodeURIComponent(id)}/share`, { method: "POST" }),
  unshare: (id: string) =>
    request<void>(`/api/v1/analyses/${encodeURIComponent(id)}/share`, { method: "DELETE" }),
  shared: (token: string) =>
    request<AnalysisResponse>(`/api/v1/shared/${encodeURIComponent(token)}`, {}, false),
  ask: (body: AdvisorRequest) =>
    request<AdvisorChatResponse>("/api/v1/advisor/chat", { method: "POST", body: JSON.stringify(body) }),
};

export interface AdvisorRequest {
  question: string;
  context: AdvisorContext;
  history?: { role: "user" | "assistant"; content: string }[];
  language?: "auto" | "en" | "ur";
  analysis_id?: string | null;
  session_id?: string | null;
}

export type StreamEvent =
  | { event: "meta"; provider: string }
  | { event: "token"; text: string }
  | ({ event: "done"; replace: boolean } & AdvisorChatResponse);

/** Parse server-sent events out of a text buffer. Returns parsed events and the unparsed rest. */
export function parseSse(buffer: string): { events: StreamEvent[]; rest: string } {
  const events: StreamEvent[] = [];
  const blocks = buffer.split("\n\n");
  const rest = blocks.pop() ?? "";
  for (const block of blocks) {
    const data = block
      .split("\n")
      .filter((line) => line.startsWith("data:"))
      .map((line) => line.slice(5).trimStart())
      .join("\n");
    if (!data) continue;
    try {
      events.push(JSON.parse(data) as StreamEvent);
    } catch {
      // ignore malformed blocks
    }
  }
  return { events, rest };
}

export async function streamAdvisor(
  body: AdvisorRequest,
  onEvent: (event: StreamEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const headers = new Headers({ "Content-Type": "application/json" });
  const token = await getAccessToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${API_URL}/api/v1/advisor/chat/stream`, {
    method: "POST",
    headers,
    body: JSON.stringify(body),
    signal,
  });
  if (!response.ok || !response.body) {
    const data = await response.json().catch(() => ({}));
    throw new ApiError(describe((data as { detail?: unknown }).detail), response.status);
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parsed = parseSse(buffer);
    buffer = parsed.rest;
    parsed.events.forEach(onEvent);
  }
  parseSse(buffer + "\n\n").events.forEach(onEvent);
}
