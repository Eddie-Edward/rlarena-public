import { useState } from 'react';
import { Button } from '@/components/ui/Button';
import { Card, CardHeader } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Slider } from '@/components/ui/Slider';
import { api, ApiError } from '@/lib/api';
import type { CreateRunRequest } from '@/lib/types';

const ALGORITHMS = [
  { label: 'DQN', value: 'dqn' },
  { label: 'Double DQN', value: 'double_dqn' },
];

interface RunLauncherProps {
  onLaunched: (runId: string) => void;
  disabled?: boolean;
}

function defaultName(): string {
  const stamp = new Date().toISOString().slice(5, 16).replace('T', '-').replace(':', '');
  return `snake-dqn-${stamp}`;
}

export function RunLauncher({ onLaunched, disabled }: RunLauncherProps) {
  const [name, setName] = useState(defaultName);
  const [seed, setSeed] = useState(42);
  const [boardSize, setBoardSize] = useState(12);
  const [episodes, setEpisodes] = useState(300);
  const [learningRate, setLearningRate] = useState('0.001');
  const [epsilonDecay, setEpsilonDecay] = useState(20000);
  const [rewardShaping, setRewardShaping] = useState(true);
  const [algorithm, setAlgorithm] = useState('dqn');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async () => {
    setError(null);
    const lr = Number.parseFloat(learningRate);
    if (!name.trim()) return setError('Please name your run.');
    if (!Number.isFinite(lr) || lr <= 0 || lr > 1) return setError('Learning rate must be in (0, 1].');

    const payload: CreateRunRequest = {
      name: name.trim(),
      seed,
      config: {
        board_size: boardSize,
        max_episodes: episodes,
        learning_rate: lr,
        epsilon_decay_steps: epsilonDecay,
        reward_shaping: rewardShaping,
        double_dqn: algorithm === 'double_dqn',
      },
    };

    setSubmitting(true);
    try {
      const { id } = await api.createRun(payload);
      onLaunched(id);
      setName(defaultName());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to launch run.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card>
      <CardHeader
        title="Launch training run"
        subtitle="Pick an algorithm (DQN or Double DQN) and hyperparameters, then start a run."
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Input
          label="Run name"
          id="run-name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="my-snake-agent"
        />
        <Input
          label="Seed"
          id="run-seed"
          type="number"
          min={0}
          value={seed}
          onChange={(e) => setSeed(Number(e.target.value))}
        />
        <Select
          label="Algorithm"
          id="run-algorithm"
          options={ALGORITHMS}
          value={algorithm}
          onChange={(e) => setAlgorithm(e.target.value)}
        />
        <Slider
          label="Board size"
          id="run-board"
          min={6}
          max={20}
          step={1}
          value={boardSize}
          display={`${boardSize} × ${boardSize}`}
          onChange={(e) => setBoardSize(Number(e.target.value))}
        />
        <Slider
          label="Episodes"
          id="run-episodes"
          min={50}
          max={1000}
          step={50}
          value={episodes}
          onChange={(e) => setEpisodes(Number(e.target.value))}
        />
        <Input
          label="Learning rate"
          id="run-lr"
          inputMode="decimal"
          value={learningRate}
          onChange={(e) => setLearningRate(e.target.value)}
          hint="Adam optimizer step size"
        />
        <Input
          label="Epsilon decay steps"
          id="run-eps"
          type="number"
          min={100}
          step={1000}
          value={epsilonDecay}
          onChange={(e) => setEpsilonDecay(Number(e.target.value))}
          hint="Steps to anneal exploration"
        />
      </div>

      <label className="mt-4 flex cursor-pointer items-center justify-between rounded-lg border border-border bg-surface/40 px-3 py-2.5">
        <span>
          <span className="block text-sm text-slate-200">Reward shaping</span>
          <span className="block text-[11px] text-muted">
            Nudge the agent toward food (+0.1 closer / −0.1 farther)
          </span>
        </span>
        <input
          type="checkbox"
          className="h-4 w-4 accent-accent"
          checked={rewardShaping}
          onChange={(e) => setRewardShaping(e.target.checked)}
        />
      </label>

      {error && <p className="mt-3 text-xs text-danger">{error}</p>}

      <div className="mt-4 flex justify-end">
        <Button onClick={submit} disabled={submitting || disabled}>
          {submitting ? 'Launching…' : '▶ Launch Training Run'}
        </Button>
      </div>
    </Card>
  );
}
