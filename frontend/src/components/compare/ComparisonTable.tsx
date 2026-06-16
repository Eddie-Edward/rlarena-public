import { formatAlgorithm, formatDuration, formatInt, formatScore } from '@/lib/format';
import type { MetricPoint, RunComparisonEntry } from '@/lib/types';
import { compareColor } from './colors';

function lastMetric(entry: RunComparisonEntry): MetricPoint | undefined {
  return entry.metrics.at(-1);
}

interface RowDef {
  label: string;
  render: (entry: RunComparisonEntry) => string;
  highlightBestEval?: boolean;
}

const ROWS: RowDef[] = [
  { label: 'Algorithm', render: (e) => formatAlgorithm(e.run.algorithm) },
  { label: 'Best eval score', render: (e) => formatScore(e.run.best_eval_score, 2), highlightBestEval: true },
  { label: 'Best train score', render: (e) => formatScore(e.run.best_train_score, 0) },
  { label: 'Episodes', render: (e) => formatInt(e.run.total_episodes) },
  { label: 'Steps', render: (e) => formatInt(e.run.total_steps) },
  { label: 'Seed', render: (e) => String(e.run.seed) },
  { label: 'Duration', render: (e) => formatDuration(e.run.duration_seconds) },
  { label: 'Final mean reward (20)', render: (e) => formatScore(lastMetric(e)?.mean_reward_20, 2) },
  { label: 'Final epsilon', render: (e) => formatScore(lastMetric(e)?.epsilon, 3) },
];

export function ComparisonTable({ entries }: { entries: RunComparisonEntry[] }) {
  const evalScores = entries
    .map((e) => e.run.best_eval_score)
    .filter((v): v is number => v != null);
  const bestEval = evalScores.length ? Math.max(...evalScores) : null;

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border text-left stat-label">
            <th className="px-3 py-2 font-medium">Metric</th>
            {entries.map((entry, idx) => (
              <th key={entry.run.id} className="px-3 py-2 text-right font-medium">
                <span className="inline-flex items-center gap-1.5 text-slate-200">
                  <span
                    className="h-2.5 w-2.5 rounded-full"
                    style={{ backgroundColor: compareColor(idx) }}
                  />
                  {entry.run.name}
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {ROWS.map((row) => (
            <tr key={row.label} className="border-b border-border/40">
              <td className="px-3 py-2 text-muted">{row.label}</td>
              {entries.map((entry) => {
                const value = row.render(entry);
                const isWinner =
                  row.highlightBestEval &&
                  bestEval != null &&
                  entry.run.best_eval_score === bestEval;
                return (
                  <td
                    key={entry.run.id}
                    className={`px-3 py-2 text-right font-mono ${
                      isWinner ? 'font-semibold text-accent' : 'text-slate-200'
                    }`}
                  >
                    {value}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
