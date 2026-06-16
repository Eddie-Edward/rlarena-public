// Up to 4 runs are compared at once; these colors are shared by the comparison
// charts and the summary table so a run keeps the same color everywhere.
export const COMPARE_COLORS = ['#22d3ee', '#34d399', '#fbbf24', '#a78bfa'];

export function compareColor(index: number): string {
  return COMPARE_COLORS[index % COMPARE_COLORS.length];
}
