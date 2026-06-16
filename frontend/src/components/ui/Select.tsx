import type { SelectHTMLAttributes } from 'react';
import { cn } from '@/lib/format';

interface Option {
  label: string;
  value: string | number;
}

interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  options: Option[];
}

export function Select({ label, options, className, id, ...props }: SelectProps) {
  return (
    <label className="block" htmlFor={id}>
      {label && <span className="mb-1.5 block stat-label">{label}</span>}
      <select
        id={id}
        className={cn(
          'w-full rounded-lg border border-border bg-surface px-3 py-2 text-sm text-slate-100 focus-ring',
          className,
        )}
        {...props}
      >
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
    </label>
  );
}
