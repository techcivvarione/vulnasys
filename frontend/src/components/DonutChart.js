import { colors } from "../theme/tokens";

export default function DonutChart({ severity }) {
  const total =
    (severity.Critical || 0) +
    (severity.High || 0) +
    (severity.Medium || 0) +
    (severity.Low || 0) +
    (severity.Info || 0);

  if (total === 0) {
    return <div style={{ color: colors.textMuted }}>No data</div>;
  }

  const data = [
    { value: severity.Critical || 0, color: colors.critical },
    { value: severity.High || 0, color: colors.high },
    { value: severity.Medium || 0, color: colors.medium },
    { value: severity.Low || 0, color: colors.low },
    { value: severity.Info || 0, color: colors.info },
  ];

  let cumulative = 0;

  const summary = `Severity breakdown: ${severity.Critical || 0} critical, ${
    severity.High || 0
  } high, ${severity.Medium || 0} medium, ${severity.Low || 0} low, ${
    severity.Info || 0
  } info, out of ${total} total.`;

  return (
    <svg width="180" height="180" viewBox="0 0 36 36" role="img" aria-label={summary}>
      <circle
        cx="18"
        cy="18"
        r="15.915"
        fill="none"
        stroke="#1a1a1a"
        strokeWidth="3.5"
      />

      {data.map((item, i) => {
        const percentage = (item.value / total) * 100;
        const dash = `${percentage} ${100 - percentage}`;
        const offset = 25 - cumulative;
        cumulative += percentage;

        return (
          <circle
            key={i}
            cx="18"
            cy="18"
            r="15.915"
            fill="none"
            stroke={item.color}
            strokeWidth="3.5"
            strokeDasharray={dash}
            strokeDashoffset={offset}
          />
        );
      })}

      <text
        x="18"
        y="18"
        textAnchor="middle"
        dominantBaseline="middle"
        fill={colors.gold}
        fontSize="5"
        fontWeight="700"
      >
        Risk
      </text>
    </svg>
  );
}
