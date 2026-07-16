import { colors } from "../theme/tokens";

export default function TrendChart({ points }) {
  if (!points || points.length === 0) {
    return <div style={{ color: colors.textMuted }}>No data</div>;
  }

  const max = Math.max(...points, 1);

  const path = points
    .map((p, i) => {
      const x = (i / (points.length - 1)) * 100;
      const y = 100 - (p / max) * 80;
      return `${i === 0 ? "M" : "L"} ${x} ${y}`;
    })
    .join(" ");

  const summary = `Trend over ${points.length} periods, ranging from ${Math.min(
    ...points
  )} to ${max}.`;

  return (
    <svg viewBox="0 0 100 100" width="100%" height="120" role="img" aria-label={summary}>
      <path
        d={path}
        fill="none"
        stroke={colors.gold}
        strokeWidth="2"
      />
      <path
        d={`${path} L 100 100 L 0 100 Z`}
        fill={colors.goldGlow}
        opacity="0.35"
      />
    </svg>
  );
}
