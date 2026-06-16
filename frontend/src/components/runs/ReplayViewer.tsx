import { useEffect, useRef, useState } from 'react';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/components/ui/EmptyState';
import { SnakeCanvas } from '@/components/dashboard/SnakeCanvas';
import { api, ApiError } from '@/lib/api';
import type { Frame } from '@/lib/types';

const BASE_FPS = 8;
const SPEEDS = [0.5, 1, 2, 4];

export function ReplayViewer({ runId }: { runId: string }) {
  const [frames, setFrames] = useState<Frame[] | null>(null);
  const [score, setScore] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    api
      .getReplay(runId)
      .then((res) => {
        if (!active) return;
        setFrames(res.frames_json);
        setScore(res.score);
        setIndex(0);
        setPlaying(res.frames_json.length > 1);
      })
      .catch((err) => {
        if (!active) return;
        setError(err instanceof ApiError && err.status === 404 ? null : 'Failed to load replay.');
      })
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [runId]);

  useEffect(() => {
    if (!playing || !frames) return;
    timerRef.current = setInterval(() => {
      setIndex((i) => {
        if (i >= frames.length - 1) {
          setPlaying(false);
          return i;
        }
        return i + 1;
      });
    }, 1000 / (BASE_FPS * speed));
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [playing, speed, frames]);

  if (loading) {
    return <p className="py-8 text-center text-sm text-muted">Loading replay…</p>;
  }
  if (error) {
    return <p className="py-8 text-center text-sm text-danger">{error}</p>;
  }
  if (!frames || frames.length === 0) {
    return (
      <EmptyState
        title="No replay yet"
        description="The best episode is saved during evaluation. Check back once the run has trained for a while."
        icon={<span>🎞️</span>}
      />
    );
  }

  const atEnd = index >= frames.length - 1;
  const togglePlay = () => {
    if (atEnd) setIndex(0);
    setPlaying((p) => !p);
  };

  return (
    <div className="flex flex-col items-center gap-4">
      <div className="flex items-center gap-2 text-xs text-muted">
        <span className="rounded-full bg-success/10 px-2.5 py-0.5 font-mono text-success">
          best score {score}
        </span>
        <span>·</span>
        <span className="font-mono">
          frame {index + 1}/{frames.length}
        </span>
      </div>

      <SnakeCanvas frame={frames[index]} pixelSize={320} showStats />

      <input
        type="range"
        min={0}
        max={frames.length - 1}
        value={index}
        onChange={(e) => {
          setPlaying(false);
          setIndex(Number(e.target.value));
        }}
        className="w-full max-w-md cursor-pointer accent-accent"
      />

      <div className="flex items-center gap-3">
        <Button size="sm" onClick={togglePlay}>
          {playing ? '⏸ Pause' : atEnd ? '↺ Replay' : '▶ Play'}
        </Button>
        <div className="flex items-center gap-1">
          {SPEEDS.map((s) => (
            <button
              key={s}
              onClick={() => setSpeed(s)}
              className={`rounded-md px-2 py-1 text-xs transition-colors ${
                speed === s ? 'bg-accent text-bg' : 'bg-panel-hi text-slate-300 hover:text-white'
              }`}
            >
              {s}×
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
