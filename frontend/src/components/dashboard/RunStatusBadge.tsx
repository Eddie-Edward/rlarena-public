import { Badge } from '@/components/ui/Badge';
import type { RunStatus } from '@/lib/types';

const STATUS_MAP: Record<
  RunStatus,
  { tone: 'neutral' | 'accent' | 'success' | 'warning' | 'danger'; label: string; live?: boolean }
> = {
  queued: { tone: 'neutral', label: 'Queued' },
  running: { tone: 'accent', label: 'Running', live: true },
  completed: { tone: 'success', label: 'Completed' },
  failed: { tone: 'danger', label: 'Failed' },
  cancelling: { tone: 'warning', label: 'Cancelling', live: true },
  cancelled: { tone: 'neutral', label: 'Cancelled' },
};

export function RunStatusBadge({ status }: { status: RunStatus }) {
  const { tone, label, live } = STATUS_MAP[status];
  return (
    <Badge tone={tone} dot={live}>
      {label}
    </Badge>
  );
}
