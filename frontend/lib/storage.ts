import type { AnalysisResponse } from "./types";

const KEY = "energyiq:latest-analysis";

export function saveLatest(analysis: AnalysisResponse): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(analysis));
  } catch {
    // storage full or blocked: the result is still on screen
  }
}

export function loadLatest(): AnalysisResponse | null {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as AnalysisResponse) : null;
  } catch {
    return null;
  }
}
