// Types mirroring the backend. REST payloads are snake_case; WebSocket event
// payloads are camelCase (matching the trainer's emitted events).

export type RunStatus =
  | 'queued'
  | 'running'
  | 'completed'
  | 'failed'
  | 'cancelling'
  | 'cancelled';

export interface RunConfig {
  board_size: number;
  max_episodes: number;
  learning_rate: number;
  epsilon_decay_steps: number;
  gamma: number;
  batch_size: number;
  reward_shaping: boolean;
  double_dqn: boolean;
}

export interface RunSummary {
  id: string;
  name: string;
  game: string;
  algorithm: string;
  status: RunStatus;
  seed: number;
  best_eval_score: number | null;
  best_train_score: number | null;
  total_episodes: number;
  total_steps: number;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  duration_seconds: number | null;
}

export interface ReplayMeta {
  id: string;
  episode: number;
  score: number;
  frame_count: number;
  created_at: string;
}

export interface RunDetail extends RunSummary {
  config: RunConfig;
  error_message: string | null;
  best_replay: ReplayMeta | null;
}

export interface MetricPoint {
  episode: number;
  step: number;
  reward: number;
  mean_reward_20: number | null;
  loss: number | null;
  epsilon: number | null;
  episode_length: number;
  eval_score: number | null;
}

export interface RunComparisonEntry {
  run: RunSummary;
  metrics: MetricPoint[];
}

export interface RunComparison {
  runs: RunComparisonEntry[];
}

export type Direction = 'up' | 'down' | 'left' | 'right';

export interface Frame {
  boardSize: number;
  snake: [number, number][];
  food: [number, number];
  direction: Direction;
  score: number;
  episode: number;
  step: number;
  done: boolean;
}

export interface ReplayResponse {
  id: string;
  run_id: string;
  episode: number;
  score: number;
  frames_json: Frame[];
  created_at: string;
}

export interface LeaderboardRow {
  rank: number;
  run_id: string;
  name: string;
  score: number;
  algorithm: string;
  game: string;
  seed: number;
  total_episodes: number;
  created_at: string;
}

export interface CreateRunRequest {
  name: string;
  seed: number;
  config: Partial<RunConfig>;
}

export interface CreateRunResponse {
  id: string;
  status: RunStatus;
}

// ---- WebSocket events (camelCase data) ----

export type RunEventType =
  | 'run_started'
  | 'episode_metric'
  | 'training_metric'
  | 'game_frame'
  | 'checkpoint_saved'
  | 'run_completed'
  | 'run_failed'
  | 'run_cancelled';

export interface EpisodeMetricData {
  episode: number;
  step: number;
  reward: number;
  meanReward20: number;
  loss: number | null;
  epsilon: number;
  episodeLength: number;
  evalScore: number | null;
  score: number;
}

export interface TrainingMetricData {
  step: number;
  loss: number;
  epsilon: number;
}

export interface RunEvent {
  type: RunEventType;
  data: Record<string, unknown>;
}
