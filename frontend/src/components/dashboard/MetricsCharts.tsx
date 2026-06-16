import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { MetricPoint } from '@/lib/types';
import { EmptyState } from '@/components/ui/EmptyState';

interface MetricsChartsProps {
  metrics: MetricPoint[];
}

const AXIS = { fill: '#8a97b0', fontSize: 10 };

const TOOLTIP_STYLE = {
  backgroundColor: '#141b2b',
  border: '1px solid #2e3a52',
  borderRadius: 8,
  fontSize: 12,
  color: '#e2e8f0',
};

interface ChartDef {
  key: keyof MetricPoint;
  title: string;
  color: string;
  connectNulls?: boolean;
}

const CHARTS: ChartDef[] = [
  { key: 'reward', title: 'Reward / episode', color: '#22d3ee' },
  { key: 'mean_reward_20', title: 'Mean reward (last 20)', color: '#34d399', connectNulls: true },
  { key: 'loss', title: 'Training loss', color: '#fbbf24', connectNulls: true },
  { key: 'epsilon', title: 'Epsilon', color: '#a78bfa', connectNulls: true },
  { key: 'episode_length', title: 'Episode length', color: '#60a5fa' },
];

function MiniChart({ metrics, def }: { metrics: MetricPoint[]; def: ChartDef }) {
  return (
    <div className="rounded-xl border border-border bg-surface/40 p-3">
      <p className="mb-2 stat-label">{def.title}</p>
      <ResponsiveContainer width="100%" height={140}>
        <LineChart data={metrics} margin={{ top: 4, right: 8, bottom: 0, left: -18 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1b2436" vertical={false} />
          <XAxis dataKey="episode" tick={AXIS} stroke="#2e3a52" />
          <YAxis tick={AXIS} stroke="#2e3a52" width={42} />
          <Tooltip contentStyle={TOOLTIP_STYLE} labelStyle={{ color: '#8a97b0' }} />
          <Line
            type="monotone"
            dataKey={def.key}
            stroke={def.color}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            connectNulls={def.connectNulls}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function MetricsCharts({ metrics }: MetricsChartsProps) {
  if (metrics.length === 0) {
    return (
      <EmptyState
        title="No metrics yet"
        description="Charts populate as episodes complete."
        icon={<span>📈</span>}
      />
    );
  }

  return (
    <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
      {CHARTS.map((def) => (
        <MiniChart key={def.key} metrics={metrics} def={def} />
      ))}
    </div>
  );
}
