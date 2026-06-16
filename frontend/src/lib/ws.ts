// WebSocket client + React hook for streaming a single run's live events.

import { useEffect, useRef, useState } from 'react';
import type {
  EpisodeMetricData,
  Frame,
  MetricPoint,
  RunEvent,
  RunStatus,
  TrainingMetricData,
} from './types';

const WS_BASE_URL = import.meta.env.VITE_WS_BASE_URL ?? 'ws://localhost:8000';

export function runWsUrl(runId: string): string {
  return `${WS_BASE_URL}/ws/runs/${runId}`;
}

const TERMINAL_EVENTS = new Set(['run_completed', 'run_failed', 'run_cancelled']);

export interface RunStreamState {
  connected: boolean;
  finished: boolean;
  status: RunStatus | null;
  episodeMetrics: MetricPoint[];
  latestFrame: Frame | null;
  latestLoss: number | null;
  latestEpsilon: number | null;
  error: string | null;
}

const INITIAL: RunStreamState = {
  connected: false,
  finished: false,
  status: null,
  episodeMetrics: [],
  latestFrame: null,
  latestLoss: null,
  latestEpsilon: null,
  error: null,
};

function toMetricPoint(d: EpisodeMetricData): MetricPoint {
  return {
    episode: d.episode,
    step: d.step,
    reward: d.reward,
    mean_reward_20: d.meanReward20,
    loss: d.loss,
    epsilon: d.epsilon,
    episode_length: d.episodeLength,
    eval_score: d.evalScore,
  };
}

/**
 * Subscribe to a run's live event stream. Reconnects with backoff until a terminal
 * event arrives or the component unmounts.
 */
export function useRunStream(runId: string | null, enabled = true): RunStreamState {
  const [state, setState] = useState<RunStreamState>(INITIAL);
  const socketRef = useRef<WebSocket | null>(null);
  const finishedRef = useRef(false);
  const attemptsRef = useRef(0);
  const reconnectRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (!runId || !enabled) return;

    setState(INITIAL);
    finishedRef.current = false;
    attemptsRef.current = 0;
    let disposed = false;

    const handleEvent = (event: RunEvent) => {
      setState((prev) => {
        const next = { ...prev };
        switch (event.type) {
          case 'run_started':
            next.status = 'running';
            break;
          case 'episode_metric': {
            const point = toMetricPoint(event.data as unknown as EpisodeMetricData);
            next.episodeMetrics = [...prev.episodeMetrics, point];
            next.status = 'running';
            if (point.loss != null) next.latestLoss = point.loss;
            if (point.epsilon != null) next.latestEpsilon = point.epsilon;
            break;
          }
          case 'training_metric': {
            const d = event.data as unknown as TrainingMetricData;
            next.latestLoss = d.loss;
            next.latestEpsilon = d.epsilon;
            break;
          }
          case 'game_frame':
            next.latestFrame = event.data as unknown as Frame;
            break;
          case 'run_completed':
            next.status = 'completed';
            next.finished = true;
            break;
          case 'run_cancelled':
            next.status = 'cancelled';
            next.finished = true;
            break;
          case 'run_failed':
            next.status = 'failed';
            next.finished = true;
            next.error = String((event.data as { error?: string })?.error ?? 'Run failed');
            break;
        }
        return next;
      });

      if (TERMINAL_EVENTS.has(event.type)) {
        finishedRef.current = true;
        socketRef.current?.close();
      }
    };

    const connect = () => {
      if (disposed || finishedRef.current) return;
      const socket = new WebSocket(runWsUrl(runId));
      socketRef.current = socket;

      socket.onopen = () => {
        attemptsRef.current = 0;
        setState((prev) => ({ ...prev, connected: true }));
      };
      socket.onmessage = (msg) => {
        try {
          handleEvent(JSON.parse(msg.data) as RunEvent);
        } catch {
          // ignore malformed frames
        }
      };
      socket.onclose = () => {
        setState((prev) => ({ ...prev, connected: false }));
        if (disposed || finishedRef.current) return;
        // Backoff reconnect (1s, 2s, ... capped at 8s).
        const delay = Math.min(8000, 1000 * 2 ** attemptsRef.current);
        attemptsRef.current += 1;
        reconnectRef.current = setTimeout(connect, delay);
      };
      socket.onerror = () => socket.close();
    };

    connect();

    return () => {
      disposed = true;
      if (reconnectRef.current) clearTimeout(reconnectRef.current);
      socketRef.current?.close();
    };
  }, [runId, enabled]);

  return state;
}
