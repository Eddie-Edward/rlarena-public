import { useCallback, useEffect, useState } from 'react';
import { Card, CardHeader } from '@/components/ui/Card';
import { HeroStats } from '@/components/dashboard/HeroStats';
import { LiveRunPanel } from '@/components/dashboard/LiveRunPanel';
import { RunLauncher } from '@/components/dashboard/RunLauncher';
import { RunTable } from '@/components/runs/RunTable';
import { api } from '@/lib/api';
import { useAppStore } from '@/lib/store';
import type { RunSummary } from '@/lib/types';

export default function Dashboard() {
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [loaded, setLoaded] = useState(false);
  const activeRunId = useAppStore((s) => s.activeRunId);
  const setActiveRunId = useAppStore((s) => s.setActiveRunId);

  const refresh = useCallback(async () => {
    try {
      setRuns(await api.listRuns());
    } catch {
      // transient; the topbar surfaces API status
    } finally {
      setLoaded(true);
    }
  }, []);

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 5000);
    return () => clearInterval(id);
  }, [refresh]);

  const activeRun = runs.find((r) => r.id === activeRunId);

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight text-slate-50">RLArena</h1>
        <p className="mt-1 text-sm text-muted">
          Train, watch, replay, and rank reinforcement-learning agents in real time.
        </p>
      </header>

      <HeroStats runs={runs} />

      {activeRunId && (
        <LiveRunPanel
          runId={activeRunId}
          runName={activeRun?.name}
          onDismiss={() => setActiveRunId(null)}
        />
      )}

      <RunLauncher
        onLaunched={(id) => {
          setActiveRunId(id);
          refresh();
        }}
      />

      <Card>
        <CardHeader title="Recent runs" subtitle="Click a run to view metrics and replays" />
        {loaded ? (
          <RunTable runs={runs} />
        ) : (
          <p className="py-8 text-center text-sm text-muted">Loading runs…</p>
        )}
      </Card>
    </div>
  );
}
