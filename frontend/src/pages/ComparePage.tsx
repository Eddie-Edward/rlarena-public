import { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Card, CardHeader } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { ComparisonCharts } from '@/components/compare/ComparisonCharts';
import { ComparisonTable } from '@/components/compare/ComparisonTable';
import { api, ApiError } from '@/lib/api';
import { formatDate, formatScore } from '@/lib/format';
import type { RunComparison, RunSummary } from '@/lib/types';

const MIN = 2;
const MAX = 4;

export default function ComparePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [comparison, setComparison] = useState<RunComparison | null>(null);
  const [error, setError] = useState<string | null>(null);

  const selectedIds = useMemo(() => {
    const raw = searchParams.get('ids');
    return raw ? raw.split(',').filter(Boolean) : [];
  }, [searchParams]);
  const idsKey = selectedIds.join(',');

  const completed = useMemo(() => runs.filter((r) => r.status === 'completed'), [runs]);

  useEffect(() => {
    api
      .listRuns()
      .then(setRuns)
      .catch(() => setRuns([]))
      .finally(() => setLoaded(true));
  }, []);

  useEffect(() => {
    setError(null);
    if (selectedIds.length < MIN || selectedIds.length > MAX) {
      setComparison(null);
      return;
    }
    let active = true;
    api
      .compareRuns(selectedIds)
      .then((res) => active && setComparison(res))
      .catch((err) => {
        if (!active) return;
        setComparison(null);
        setError(err instanceof ApiError ? err.message : 'Failed to load comparison.');
      });
    return () => {
      active = false;
    };
  }, [idsKey]); // eslint-disable-line react-hooks/exhaustive-deps

  const toggle = (id: string) => {
    const next = selectedIds.includes(id)
      ? selectedIds.filter((x) => x !== id)
      : [...selectedIds, id];
    if (next.length > MAX) return; // cap at MAX
    setSearchParams(next.length ? { ids: next.join(',') } : {});
  };

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight text-slate-50">Compare runs</h1>
        <p className="mt-1 text-sm text-muted">
          Select 2–4 completed runs to compare their training curves and final metrics
          side by side.
        </p>
      </header>

      {!loaded ? (
        <p className="py-8 text-center text-sm text-muted">Loading runs…</p>
      ) : completed.length < MIN ? (
        <EmptyState
          title="Not enough completed runs"
          description="You need at least 2 completed runs to compare. Launch and finish a couple of runs first."
          icon={<span>📊</span>}
          action={
            <Link to="/" className="text-accent">
              ← Go to dashboard
            </Link>
          }
        />
      ) : (
        <>
          <Card>
            <CardHeader
              title="Select runs"
              subtitle={`${selectedIds.length}/${MAX} selected · choose 2–4`}
            />
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              {completed.map((run) => {
                const checked = selectedIds.includes(run.id);
                const atCap = !checked && selectedIds.length >= MAX;
                return (
                  <label
                    key={run.id}
                    className={`flex cursor-pointer items-center gap-3 rounded-lg border px-3 py-2 transition-colors ${
                      checked
                        ? 'border-accent/50 bg-accent/5'
                        : 'border-border bg-surface/40 hover:border-border-hi'
                    } ${atCap ? 'cursor-not-allowed opacity-50' : ''}`}
                  >
                    <input
                      type="checkbox"
                      className="h-4 w-4 accent-accent"
                      checked={checked}
                      disabled={atCap}
                      onChange={() => toggle(run.id)}
                    />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm text-slate-100">{run.name}</span>
                      <span className="block text-[11px] text-muted">
                        eval {formatScore(run.best_eval_score, 1)} · {run.total_episodes} eps ·{' '}
                        {formatDate(run.created_at)}
                      </span>
                    </span>
                  </label>
                );
              })}
            </div>
          </Card>

          {error && <p className="text-sm text-danger">{error}</p>}

          {selectedIds.length < MIN ? (
            <EmptyState
              title="Select at least 2 runs"
              description="Pick 2–4 runs above to see the comparison charts and table."
              icon={<span>🆚</span>}
            />
          ) : comparison ? (
            <>
              <Card>
                <CardHeader title="Training curves" subtitle="One line per run, per metric" />
                <ComparisonCharts entries={comparison.runs} />
              </Card>
              <Card>
                <CardHeader title="Summary" subtitle="Final metrics side by side" />
                <ComparisonTable entries={comparison.runs} />
              </Card>
            </>
          ) : (
            <p className="py-8 text-center text-sm text-muted">Loading comparison…</p>
          )}
        </>
      )}
    </div>
  );
}
