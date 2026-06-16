import type { ReactNode } from 'react';
import { Card, CardHeader } from '@/components/ui/Card';
import { RunStatusBadge } from '@/components/dashboard/RunStatusBadge';
import { formatDate, formatDuration, formatInt, formatScore } from '@/lib/format';
import type { RunDetail as RunDetailType } from '@/lib/types';

function Field({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div>
      <p className="stat-label">{label}</p>
      <p className="mt-0.5 font-mono text-sm text-slate-100">{value}</p>
    </div>
  );
}

export function RunDetail({ run }: { run: RunDetailType }) {
  const c = run.config;
  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <Card>
        <CardHeader
          title={
            <span className="flex items-center gap-2">
              {run.name} <RunStatusBadge status={run.status} />
            </span>
          }
          subtitle={`${run.game} · ${run.algorithm} · seed ${run.seed}`}
        />
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
          <Field label="Best eval" value={<span className="text-accent">{formatScore(run.best_eval_score, 2)}</span>} />
          <Field label="Best train" value={formatScore(run.best_train_score, 0)} />
          <Field label="Episodes" value={formatInt(run.total_episodes)} />
          <Field label="Steps" value={formatInt(run.total_steps)} />
          <Field label="Duration" value={formatDuration(run.duration_seconds)} />
          <Field label="Created" value={formatDate(run.created_at)} />
        </div>
        {run.error_message && (
          <div className="mt-4 rounded-lg border border-danger/30 bg-danger/10 p-3 text-xs text-danger">
            {run.error_message}
          </div>
        )}
      </Card>

      <Card>
        <CardHeader title="Configuration" subtitle="Hyperparameters used for this run" />
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
          <Field label="Board size" value={`${c.board_size} × ${c.board_size}`} />
          <Field label="Max episodes" value={formatInt(c.max_episodes)} />
          <Field label="Learning rate" value={c.learning_rate} />
          <Field label="Gamma" value={c.gamma} />
          <Field label="Batch size" value={c.batch_size} />
          <Field label="Epsilon decay" value={formatInt(c.epsilon_decay_steps)} />
          <Field label="Reward shaping" value={c.reward_shaping ? 'on' : 'off'} />
        </div>
      </Card>
    </div>
  );
}
