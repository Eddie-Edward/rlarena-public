import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/Button';
import { Card, CardHeader } from '@/components/ui/Card';
import { MetricsCharts } from './MetricsCharts';
import { SnakeCanvas } from './SnakeCanvas';
import { RunStatusBadge } from './RunStatusBadge';
import { api } from '@/lib/api';
import { formatScore } from '@/lib/format';
import { useRunStream } from '@/lib/ws';
import type { RunStatus } from '@/lib/types';

interface LiveRunPanelProps {
  runId: string;
  runName?: string;
  onDismiss?: () => void;
}

export function LiveRunPanel({ runId, runName, onDismiss }: LiveRunPanelProps) {
  const stream = useRunStream(runId);
  const [cancelling, setCancelling] = useState(false);
  const status: RunStatus = stream.status ?? 'queued';
  const lastEpisode = stream.episodeMetrics.at(-1);

  const cancel = async () => {
    setCancelling(true);
    try {
      await api.cancelRun(runId);
    } finally {
      setCancelling(false);
    }
  };

  const active = status === 'running' || status === 'queued' || status === 'cancelling';

  return (
    <Card>
      <CardHeader
        title={
          <span className="flex items-center gap-2">
            {runName ?? 'Live run'}
            <RunStatusBadge status={status} />
            {!stream.connected && active && (
              <span className="text-[11px] text-muted">connecting…</span>
            )}
          </span>
        }
        subtitle={
          lastEpisode
            ? `Episode ${lastEpisode.episode} · ε ${formatScore(stream.latestEpsilon, 3)}`
            : 'Waiting for the worker to pick up the job…'
        }
        action={
          <div className="flex gap-2">
            <Link to={`/runs/${runId}`}>
              <Button variant="secondary" size="sm">
                Details
              </Button>
            </Link>
            {active ? (
              <Button variant="danger" size="sm" onClick={cancel} disabled={cancelling}>
                {cancelling ? 'Cancelling…' : 'Cancel'}
              </Button>
            ) : (
              onDismiss && (
                <Button variant="ghost" size="sm" onClick={onDismiss}>
                  Dismiss
                </Button>
              )
            )}
          </div>
        }
      />

      {stream.error && <p className="mb-3 text-xs text-danger">{stream.error}</p>}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[360px_1fr]">
        <div>
          <SnakeCanvas frame={stream.latestFrame} pixelSize={360} />
        </div>
        <div className="min-w-0">
          <MetricsCharts metrics={stream.episodeMetrics} />
        </div>
      </div>
    </Card>
  );
}
