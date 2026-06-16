import { useNavigate } from 'react-router-dom';
import { EmptyState } from '@/components/ui/EmptyState';
import { formatAlgorithm, formatDate, formatScore } from '@/lib/format';
import type { LeaderboardRow } from '@/lib/types';

const MEDALS = ['🥇', '🥈', '🥉'];

export function LeaderboardTable({ rows }: { rows: LeaderboardRow[] }) {
  const navigate = useNavigate();

  if (rows.length === 0) {
    return (
      <EmptyState
        title="Leaderboard is empty"
        description="Complete a training run to claim the top spot."
        icon={<span>🏆</span>}
      />
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border text-left stat-label">
            <th className="px-3 py-2 font-medium">Rank</th>
            <th className="px-3 py-2 font-medium">Run</th>
            <th className="px-3 py-2 text-right font-medium">Score</th>
            <th className="px-3 py-2 font-medium">Algorithm</th>
            <th className="px-3 py-2 text-right font-medium">Seed</th>
            <th className="px-3 py-2 text-right font-medium">Episodes</th>
            <th className="px-3 py-2 text-right font-medium">Created</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr
              key={row.run_id}
              onClick={() => navigate(`/runs/${row.run_id}`)}
              className="cursor-pointer border-b border-border/50 transition-colors hover:bg-panel-hi/50"
            >
              <td className="px-3 py-3 font-mono text-slate-300">
                {MEDALS[row.rank - 1] ?? `#${row.rank}`}
              </td>
              <td className="px-3 py-3 font-medium text-slate-100">{row.name}</td>
              <td className="px-3 py-3 text-right font-mono text-lg font-semibold text-accent">
                {formatScore(row.score, 1)}
              </td>
              <td className="px-3 py-3 text-slate-300">{formatAlgorithm(row.algorithm)}</td>
              <td className="px-3 py-3 text-right font-mono text-slate-400">{row.seed}</td>
              <td className="px-3 py-3 text-right font-mono text-slate-400">
                {row.total_episodes}
              </td>
              <td className="px-3 py-3 text-right text-muted">{formatDate(row.created_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
