import { useEffect, useState } from 'react';
import { Card, CardHeader } from '@/components/ui/Card';
import { LeaderboardTable } from '@/components/leaderboard/LeaderboardTable';
import { api } from '@/lib/api';
import type { LeaderboardRow } from '@/lib/types';

export default function LeaderboardPage() {
  const [rows, setRows] = useState<LeaderboardRow[]>([]);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    api
      .getLeaderboard()
      .then(setRows)
      .catch(() => setRows([]))
      .finally(() => setLoaded(true));
  }, []);

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight text-slate-50">Leaderboard</h1>
        <p className="mt-1 text-sm text-muted">
          Best completed Snake runs, ranked by greedy evaluation score.
        </p>
      </header>

      <Card>
        <CardHeader title="Top agents" subtitle="Highest mean eval score across 5 greedy episodes" />
        {loaded ? (
          <LeaderboardTable rows={rows} />
        ) : (
          <p className="py-8 text-center text-sm text-muted">Loading leaderboard…</p>
        )}
      </Card>
    </div>
  );
}
