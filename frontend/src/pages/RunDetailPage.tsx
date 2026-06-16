import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Card, CardHeader } from '@/components/ui/Card';
import { MetricsCharts } from '@/components/dashboard/MetricsCharts';
import { SnakeCanvas } from '@/components/dashboard/SnakeCanvas';
import { RunDetail } from '@/components/runs/RunDetail';
import { ModelCard } from '@/components/runs/ModelCard';
import { ReplayViewer } from '@/components/runs/ReplayViewer';
import { EmptyState } from '@/components/ui/EmptyState';
import { api } from '@/lib/api';
import { formatScore } from '@/lib/format';
import { useRunStream } from '@/lib/ws';
import type { MetricPoint, RunDetail as RunDetailType } from '@/lib/types';

const ACTIVE = new Set(['queued', 'running', 'cancelling']);

export default function RunDetailPage() {
  const { runId } = useParams<{ runId: string }>();
  const [run, setRun] = useState<RunDetailType | null>(null);
  const [metrics, setMetrics] = useState<MetricPoint[]>([]);
  const [error, setError] = useState<string | null>(null);

  const isActive = run ? ACTIVE.has(run.status) : false;
  const stream = useRunStream(runId ?? null, isActive);

  const load = useCallback(async () => {
    if (!runId) return;
    try {
      const [detail, mets] = await Promise.all([api.getRun(runId), api.getMetrics(runId)]);
      setRun(detail);
      setMetrics(mets);
    } catch {
      setError('Run not found.');
    }
  }, [runId]);

  useEffect(() => {
    load();
  }, [load]);

  // While the run is active, keep polling the persisted detail/metrics.
  useEffect(() => {
    if (!isActive) return;
    const id = setInterval(load, 5000);
    return () => clearInterval(id);
  }, [isActive, load]);

  // Reload once the live stream reports the run finished (to fetch the replay).
  useEffect(() => {
    if (stream.finished) load();
  }, [stream.finished, load]);

  if (error) {
    return (
      <EmptyState
        title={error}
        description="It may have been removed, or the id is invalid."
        action={
          <Link to="/" className="text-accent">
            ← Back to dashboard
          </Link>
        }
      />
    );
  }

  if (!run) {
    return <p className="py-12 text-center text-sm text-muted">Loading run…</p>;
  }

  const chartMetrics =
    isActive && stream.episodeMetrics.length > metrics.length ? stream.episodeMetrics : metrics;
  const recent = [...chartMetrics].slice(-12).reverse();

  return (
    <div className="space-y-6">
      <Link to="/" className="text-xs text-muted hover:text-accent">
        ← Dashboard
      </Link>

      <RunDetail run={run} />

      <ModelCard run={run} />

      {isActive && (
        <Card>
          <CardHeader title="Live board" subtitle="Streaming as the agent trains" />
          <div className="flex justify-center">
            <SnakeCanvas frame={stream.latestFrame} pixelSize={320} />
          </div>
        </Card>
      )}

      <Card>
        <CardHeader title="Training metrics" subtitle={`${chartMetrics.length} episodes recorded`} />
        <MetricsCharts metrics={chartMetrics} />
      </Card>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader title="Best episode replay" subtitle="Greedy policy, highest-scoring eval" />
          <ReplayViewer runId={run.id} />
        </Card>

        <Card>
          <CardHeader title="Episode history" subtitle="Most recent episodes" />
          {recent.length === 0 ? (
            <p className="py-6 text-center text-sm text-muted">No episodes yet.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-border text-left stat-label">
                    <th className="px-2 py-2">Ep</th>
                    <th className="px-2 py-2 text-right">Reward</th>
                    <th className="px-2 py-2 text-right">Mean20</th>
                    <th className="px-2 py-2 text-right">Loss</th>
                    <th className="px-2 py-2 text-right">ε</th>
                    <th className="px-2 py-2 text-right">Len</th>
                    <th className="px-2 py-2 text-right">Eval</th>
                  </tr>
                </thead>
                <tbody className="font-mono text-slate-300">
                  {recent.map((m) => (
                    <tr key={m.episode} className="border-b border-border/40">
                      <td className="px-2 py-1.5">{m.episode}</td>
                      <td className="px-2 py-1.5 text-right">{formatScore(m.reward, 1)}</td>
                      <td className="px-2 py-1.5 text-right">{formatScore(m.mean_reward_20, 1)}</td>
                      <td className="px-2 py-1.5 text-right">{formatScore(m.loss, 3)}</td>
                      <td className="px-2 py-1.5 text-right">{formatScore(m.epsilon, 2)}</td>
                      <td className="px-2 py-1.5 text-right">{m.episode_length}</td>
                      <td className="px-2 py-1.5 text-right text-accent">
                        {formatScore(m.eval_score, 1)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
