import { useEffect, useRef } from 'react';
import type { Frame } from '@/lib/types';
import { EmptyState } from '@/components/ui/EmptyState';

interface SnakeCanvasProps {
  frame: Frame | null;
  /** Rendered pixel size of the (square) board. */
  pixelSize?: number;
  showStats?: boolean;
}

const COLORS = {
  board: '#0b1018',
  grid: '#1b2436',
  body: '#22d3ee',
  head: '#a5f3fc',
  food: '#34d399',
};

function draw(canvas: HTMLCanvasElement, frame: Frame, pixelSize: number) {
  const dpr = window.devicePixelRatio || 1;
  canvas.width = pixelSize * dpr;
  canvas.height = pixelSize * dpr;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  ctx.scale(dpr, dpr);

  const n = frame.boardSize;
  const cell = pixelSize / n;

  // Board background.
  ctx.fillStyle = COLORS.board;
  ctx.fillRect(0, 0, pixelSize, pixelSize);

  // Grid lines.
  ctx.strokeStyle = COLORS.grid;
  ctx.lineWidth = 1;
  for (let i = 1; i < n; i += 1) {
    ctx.beginPath();
    ctx.moveTo(i * cell, 0);
    ctx.lineTo(i * cell, pixelSize);
    ctx.moveTo(0, i * cell);
    ctx.lineTo(pixelSize, i * cell);
    ctx.stroke();
  }

  const pad = Math.max(1, cell * 0.08);
  const radius = Math.max(2, cell * 0.18);

  const roundRect = (x: number, y: number, color: string) => {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.roundRect(x * cell + pad, y * cell + pad, cell - pad * 2, cell - pad * 2, radius);
    ctx.fill();
  };

  // Food.
  roundRect(frame.food[0], frame.food[1], COLORS.food);

  // Snake (head first).
  frame.snake.forEach(([x, y], idx) => {
    roundRect(x, y, idx === 0 ? COLORS.head : COLORS.body);
  });
}

export function SnakeCanvas({ frame, pixelSize = 360, showStats = true }: SnakeCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    if (frame && canvasRef.current) draw(canvasRef.current, frame, pixelSize);
  }, [frame, pixelSize]);

  if (!frame) {
    return (
      <EmptyState
        title="Waiting for frames…"
        description="The board appears once the agent starts playing."
        icon={<span>🎮</span>}
      />
    );
  }

  return (
    <div className="flex flex-col items-center gap-3">
      <canvas
        ref={canvasRef}
        style={{ width: pixelSize, height: pixelSize }}
        className="rounded-xl border border-border shadow-card"
      />
      {showStats && (
        <div className="flex w-full justify-around text-center">
          <Stat label="Score" value={frame.score} />
          <Stat label="Episode" value={frame.episode} />
          <Stat label="Step" value={frame.step} />
        </div>
      )}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div>
      <p className="stat-label">{label}</p>
      <p className="font-mono text-lg font-semibold text-slate-100">{value}</p>
    </div>
  );
}
