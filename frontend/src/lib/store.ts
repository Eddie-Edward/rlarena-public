// Minimal global UI state (Zustand). Tracks the run currently being watched live
// on the dashboard so the launcher and the live panel stay in sync.

import { create } from 'zustand';

interface AppState {
  activeRunId: string | null;
  setActiveRunId: (runId: string | null) => void;
}

export const useAppStore = create<AppState>()((set) => ({
  activeRunId: null,
  setActiveRunId: (runId) => set({ activeRunId: runId }),
}));
