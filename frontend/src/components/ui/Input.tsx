import type { InputHTMLAttributes } from 'react';
import { cn } from '@/lib/format';

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  hint?: string;
}

export function Input({ label, hint, className, id, ...props }: InputProps) {
  return (
    <label className="block" htmlFor={id}>
      {label && <span className="mb-1.5 block stat-label">{label}</span>}
      <input
        id={id}
        className={cn(
          'w-full rounded-lg border border-border bg-surface px-3 py-2 text-sm text-slate-100',
          'placeholder:text-muted/60 focus-ring',
          className,
        )}
        {...props}
      />
      {hint && <span className="mt-1 block text-[11px] text-muted">{hint}</span>}
    </label>
  );
}
