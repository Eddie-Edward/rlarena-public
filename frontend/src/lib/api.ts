// Typed REST client for the RLArena backend.

import type {
  CreateRunRequest,
  CreateRunResponse,
  LeaderboardRow,
  MetricPoint,
  ReplayResponse,
  RunComparison,
  RunDetail,
  RunSummary,
} from './types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

async function http<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      if (body?.detail) detail = typeof body.detail === 'string' ? body.detail : detail;
    } catch {
      // non-JSON error body; keep statusText
    }
    throw new ApiError(res.status, detail);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  apiBaseUrl: API_BASE_URL,

  health: () => http<{ status: string; service: string; version: string }>('/health'),

  listRuns: () => http<RunSummary[]>('/api/runs'),

  getRun: (runId: string) => http<RunDetail>(`/api/runs/${runId}`),

  createRun: (payload: CreateRunRequest) =>
    http<CreateRunResponse>('/api/runs', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  cancelRun: (runId: string) =>
    http<RunSummary>(`/api/runs/${runId}/cancel`, { method: 'POST' }),

  getMetrics: (runId: string) => http<MetricPoint[]>(`/api/runs/${runId}/metrics`),

  compareRuns: (ids: string[]) =>
    http<RunComparison>(`/api/runs/compare?ids=${ids.map(encodeURIComponent).join(',')}`),

  getReplay: (runId: string) => http<ReplayResponse>(`/api/runs/${runId}/replay`),

  getLeaderboard: (game = 'snake', limit = 20) =>
    http<LeaderboardRow[]>(`/api/leaderboard?game=${game}&limit=${limit}`),
};
