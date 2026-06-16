import { useNavigate } from 'react-router-dom';
import { RunStatusBadge } from '@/components/dashboard/RunStatusBadge';
import { EmptyState } from '@/components/ui/EmptyState';
import { formatAlgorithm, formatDate, formatDuration, formatScore } from '@/lib/format';
import type { RunSummary } from '@/lib/types';

export function RunTable({ runs }: { runs: RunSummary[] }) {
  const navigate = useNavigate();

  if (runs.length === 0) {
    return (
      <EmptyState
        title="No runs yet"
        description="Launch your first training run to see it here."
        icon={<span>🗂️</span>}
      />
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border text-left stat-label">
            <th className="px-3 py-2 font-medium">Run</th>
            <th className="px-3 py-2 font-medium">Status</th>
            <th className="px-3 py-2 text-right font-medium">Best score</th>
            <th className="px-3 py-2 text-right font-medium">Episodes</th>
            <th className="px-3 py-2 text-right font-medium">Duration</th>
            <th className="px-3 py-2 text-right font-medium">Created</th>
          </tr>
        </thead>
        <tbody>
          {runs.map((run) => (
            <tr
              key={run.id}
              onClick={() => navigate(`/runs/${run.id}`)}
              className="cursor-pointer border-b border-border/50 transition-colors hover:bg-panel-hi/50"
            >
              <td className="px-3 py-3">
                <span className="font-medium text-slate-100">{run.name}</span>
                <span className="ml-2 font-mono text-[11px] text-muted">
                  {formatAlgorithm(run.algorithm)} · seed {run.seed}
                </span>
              </td>
              <td className="px-3 py-3">
                <RunStatusBadge status={run.status} />
              </td>
              <td className="px-3 py-3 text-right font-mono text-accent">
                {formatScore(run.best_eval_score, 1)}
              </td>
              <td className="px-3 py-3 text-right font-mono text-slate-300">
                {run.total_episodes}
              </td>
              <td className="px-3 py-3 text-right font-mono text-slate-300">
                {formatDuration(run.duration_seconds)}
              </td>
              <td className="px-3 py-3 text-right text-muted">{formatDate(run.created_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
