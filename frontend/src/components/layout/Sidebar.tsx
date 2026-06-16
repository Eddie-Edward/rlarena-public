import { NavLink } from 'react-router-dom';
import { cn } from '@/lib/format';

const NAV = [
  { to: '/', label: 'Dashboard', icon: '◧', end: true },
  { to: '/compare', label: 'Compare', icon: '⇄', end: false },
  { to: '/leaderboard', label: 'Leaderboard', icon: '▤', end: false },
];

export function Sidebar() {
  return (
    <aside className="hidden w-56 shrink-0 flex-col border-r border-border bg-surface/60 px-3 py-5 md:flex">
      <div className="mb-8 flex items-center gap-2 px-2">
        <span className="grid h-8 w-8 place-items-center rounded-lg bg-accent/15 text-accent">
          🐍
        </span>
        <div>
          <p className="text-sm font-bold tracking-tight text-slate-100">RLArena</p>
          <p className="text-[10px] uppercase tracking-wider text-muted">RL Experiment Lab</p>
        </div>
      </div>

      <nav className="flex flex-col gap-1">
        {NAV.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors',
                isActive
                  ? 'bg-panel-hi text-accent'
                  : 'text-slate-400 hover:bg-panel hover:text-slate-200',
              )
            }
          >
            <span className="text-base leading-none opacity-80">{item.icon}</span>
            {item.label}
          </NavLink>
        ))}
      </nav>

      <div className="mt-auto px-2 pt-6 text-[11px] leading-relaxed text-muted">
        <p>Snake · DQN</p>
        <p className="mt-1">CPU-friendly training</p>
      </div>
    </aside>
  );
}
