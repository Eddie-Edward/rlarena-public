import type { ReactNode } from 'react';
import { Card } from '@/components/ui/Card';
import { formatScore } from '@/lib/format';
import type { RunSummary } from '@/lib/types';

const ACTIVE = new Set(['queued', 'running', 'cancelling']);

function StatCard({ label, value, accent }: { label: string; value: ReactNode; accent?: boolean }) {
  return (
    <Card className="flex flex-col gap-1">
      <span className="stat-label">{label}</span>
      <span
        className={`font-mono text-3xl font-semibold ${accent ? 'text-accent' : 'text-slate-100'}`}
      >
        {value}
      </span>
    </Card>
  );
}

export function HeroStats({ runs }: { runs: RunSummary[] }) {
  const completed = runs.filter((r) => r.status === 'completed');
  const active = runs.filter((r) => ACTIVE.has(r.status));
  const bestScore = completed.reduce<number | null>((best, r) => {
    if (r.best_eval_score == null) return best;
    return best == null ? r.best_eval_score : Math.max(best, r.best_eval_score);
  }, null);

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
      <StatCard label="Completed runs" value={completed.length} />
      <StatCard label="Best eval score" value={formatScore(bestScore, 1)} accent />
      <StatCard label="Active runs" value={active.length} />
    </div>
  );
}
