import type { InputHTMLAttributes } from 'react';
import { cn } from '@/lib/format';

interface SliderProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'type'> {
  label?: string;
  value: number;
  display?: string;
}

export function Slider({ label, value, display, className, id, ...props }: SliderProps) {
  return (
    <label className="block" htmlFor={id}>
      {label && (
        <span className="mb-1.5 flex items-center justify-between">
          <span className="stat-label">{label}</span>
          <span className="font-mono text-xs text-accent">{display ?? value}</span>
        </span>
      )}
      <input
        id={id}
        type="range"
        value={value}
        className={cn('w-full accent-accent cursor-pointer', className)}
        {...props}
      />
    </label>
  );
}
