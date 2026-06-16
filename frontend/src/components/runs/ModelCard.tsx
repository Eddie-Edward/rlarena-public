import type { ReactNode } from 'react';
import { Card, CardHeader } from '@/components/ui/Card';
import { formatAlgorithm, formatDuration, formatInt, formatScore } from '@/lib/format';
import type { RunDetail } from '@/lib/types';

function Field({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div>
      <p className="stat-label">{label}</p>
      <p className="mt-0.5 font-mono text-sm text-slate-100">{value}</p>
    </div>
  );
}

function Block({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <p className="stat-label">{label}</p>
      <p className="mt-1 text-sm leading-relaxed text-slate-300">{children}</p>
    </div>
  );
}

/**
 * A model card: a compact, honest, reproducible spec of the run. Observation/action
 * descriptions are static facts about the Snake env; everything else comes from the
 * run's own config and recorded results (no fabricated numbers).
 */
export function ModelCard({ run }: { run: RunDetail }) {
  const c = run.config;
  const shaping = c.reward_shaping
    ? '+10 food, −10 death, −0.01/step, ±0.1 toward/away from food'
    : '+10 food, −10 death, −0.01/step';

  return (
    <Card>
      <CardHeader
        title="Model card"
        subtitle="Reproducible spec for this experiment"
      />

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <Field label="Algorithm" value={formatAlgorithm(run.algorithm)} />
        <Field label="Environment" value="Snake (custom)" />
        <Field label="Seed" value={run.seed} />
        <Field label="Board size" value={`${c.board_size} × ${c.board_size}`} />
        <Field label="Episodes" value={formatInt(c.max_episodes)} />
        <Field label="Learning rate" value={c.learning_rate} />
        <Field label="Epsilon decay" value={`${formatInt(c.epsilon_decay_steps)} steps`} />
        <Field label="Reward shaping" value={c.reward_shaping ? 'on' : 'off'} />
        <Field
          label="Best eval score"
          value={<span className="text-accent">{formatScore(run.best_eval_score, 2)}</span>}
        />
        <Field label="Duration" value={formatDuration(run.duration_seconds)} />
      </div>

      <div className="mt-5 grid grid-cols-1 gap-4 border-t border-border/60 pt-4 lg:grid-cols-2">
        <Block label="Observation space">
          <code className="text-accent">Box(20)</code> — feature vector: 3 danger sensors
          (straight/right/left), 4-way heading one-hot, 4 food-direction flags, normalized
          head (2) and food (2) positions, normalized snake length (1), and 4 normalized
          wall distances. No pixels.
        </Block>
        <Block label="Action space">
          <code className="text-accent">Discrete(3)</code> relative to heading — 0: go
          straight, 1: turn right, 2: turn left.
        </Block>
        <Block label="Reward function">{shaping}.</Block>
        <Block label="TD target">
          {run.algorithm === 'double_dqn' ? (
            <>
              Double DQN — the next action is selected by the online network and evaluated
              by the target network, reducing DQN&apos;s maximization bias.
            </>
          ) : (
            <>
              Vanilla DQN — bootstraps from <code className="text-accent">max</code> Q of the
              target network.
            </>
          )}
        </Block>
        <Block label="Evaluation">
          Greedy (epsilon = 0) over 5 episodes every 25 training episodes; the best episode
          is saved as the replay. Leaderboard ranks by mean eval score.
        </Block>
      </div>

      <div className="mt-5 border-t border-border/60 pt-4">
        <p className="stat-label">Limitations</p>
        <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-slate-300">
          <li>CPU-friendly DQN tuned for fast, watchable runs — not state-of-the-art scores.</li>
          <li>Single seed per run; no averaging across seeds.</li>
          <li>Compact feature-vector state, so the agent cannot see the full board layout.</li>
          <li>Eval score is unadjusted for run length or compute budget.</li>
        </ul>
      </div>
    </Card>
  );
}
