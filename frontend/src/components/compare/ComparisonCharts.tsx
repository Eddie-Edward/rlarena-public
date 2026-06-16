import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { MetricPoint, RunComparisonEntry } from '@/lib/types';
import { compareColor } from './colors';

interface ComparisonChartsProps {
  entries: RunComparisonEntry[];
}

const AXIS = { fill: '#8a97b0', fontSize: 10 };

const TOOLTIP_STYLE = {
  backgroundColor: '#141b2b',
  border: '1px solid #2e3a52',
  borderRadius: 8,
  fontSize: 12,
  color: '#e2e8f0',
};

const METRICS: { key: keyof MetricPoint; title: string }[] = [
  { key: 'reward', title: 'Reward / episode' },
  { key: 'mean_reward_20', title: 'Mean reward (last 20)' },
  { key: 'loss', title: 'Training loss' },
  { key: 'epsilon', title: 'Epsilon' },
  { key: 'episode_length', title: 'Episode length' },
  { key: 'eval_score', title: 'Eval score' },
];

type Row = Record<string, number | null>;

/** Merge each run's metric series into rows keyed by episode: { episode, s0, s1, ... }. */
function mergeByEpisode(entries: RunComparisonEntry[], key: keyof MetricPoint): Row[] {
  const byEpisode = new Map<number, Row>();
  entries.forEach((entry, idx) => {
    for (const point of entry.metrics) {
      const row = byEpisode.get(point.episode) ?? { episode: point.episode };
      row[`s${idx}`] = point[key];
      byEpisode.set(point.episode, row);
    }
  });
  return [...byEpisode.values()].sort((a, b) => (a.episode ?? 0) - (b.episode ?? 0));
}

function MiniChart({ entries, title, dataKey }: { entries: RunComparisonEntry[]; title: string; dataKey: keyof MetricPoint }) {
  const data = mergeByEpisode(entries, dataKey);
  return (
    <div className="rounded-xl border border-border bg-surface/40 p-3">
      <p className="mb-2 stat-label">{title}</p>
      <ResponsiveContainer width="100%" height={150}>
        <LineChart data={data} margin={{ top: 4, right: 8, bottom: 0, left: -18 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1b2436" vertical={false} />
          <XAxis dataKey="episode" tick={AXIS} stroke="#2e3a52" />
          <YAxis tick={AXIS} stroke="#2e3a52" width={42} />
          <Tooltip contentStyle={TOOLTIP_STYLE} labelStyle={{ color: '#8a97b0' }} />
          {entries.map((entry, idx) => (
            <Line
              key={entry.run.id}
              type="monotone"
              dataKey={`s${idx}`}
              name={entry.run.name}
              stroke={compareColor(idx)}
              strokeWidth={2}
              dot={false}
              isAnimationActive={false}
              connectNulls
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function ComparisonCharts({ entries }: ComparisonChartsProps) {
  return (
    <div>
      <div className="mb-4 flex flex-wrap gap-x-5 gap-y-2">
        {entries.map((entry, idx) => (
          <span key={entry.run.id} className="flex items-center gap-2 text-xs text-slate-300">
            <span
              className="h-2.5 w-2.5 rounded-full"
              style={{ backgroundColor: compareColor(idx) }}
            />
            {entry.run.name}
          </span>
        ))}
      </div>
      <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
        {METRICS.map((m) => (
          <MiniChart key={m.key} entries={entries} title={m.title} dataKey={m.key} />
        ))}
      </div>
    </div>
  );
}
