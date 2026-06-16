// Small formatting + className helpers.

export function cn(...classes: (string | false | null | undefined)[]): string {
  return classes.filter(Boolean).join(' ');
}

export function formatDuration(seconds: number | null | undefined): string {
  if (seconds == null) return '—';
  const s = Math.max(0, Math.round(seconds));
  if (s < 60) return `${s}s`;
  const m = Math.floor(s / 60);
  const rem = s % 60;
  if (m < 60) return `${m}m ${rem}s`;
  const h = Math.floor(m / 60);
  return `${h}h ${m % 60}m`;
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '—';
  return d.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function formatScore(value: number | null | undefined, digits = 2): string {
  if (value == null) return '—';
  return value.toFixed(digits);
}

export function formatInt(value: number | null | undefined): string {
  if (value == null) return '—';
  return value.toLocaleString();
}

const ALGORITHM_LABELS: Record<string, string> = {
  dqn: 'DQN',
  double_dqn: 'Double DQN',
};

export function formatAlgorithm(algorithm: string): string {
  return ALGORITHM_LABELS[algorithm] ?? algorithm.toUpperCase();
}
