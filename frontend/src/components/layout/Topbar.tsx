import { useEffect, useState } from 'react';
import { Badge } from '@/components/ui/Badge';
import { api } from '@/lib/api';

export function Topbar() {
  const [online, setOnline] = useState<boolean | null>(null);

  useEffect(() => {
    let active = true;
    const check = () =>
      api
        .health()
        .then(() => active && setOnline(true))
        .catch(() => active && setOnline(false));
    check();
    const id = setInterval(check, 10000);
    return () => {
      active = false;
      clearInterval(id);
    };
  }, []);

  return (
    <header className="flex h-14 items-center justify-between border-b border-border bg-surface/60 px-5 backdrop-blur">
      <div className="flex items-center gap-2 md:hidden">
        <span className="text-lg">🐍</span>
        <span className="text-sm font-bold text-slate-100">RLArena</span>
      </div>
      <div className="hidden text-xs text-muted md:block">
        Reinforcement-learning experiment platform
      </div>
      <Badge tone={online ? 'success' : online === false ? 'danger' : 'neutral'} dot={!!online}>
        {online == null ? 'Checking API…' : online ? 'API online' : 'API offline'}
      </Badge>
    </header>
  );
}
