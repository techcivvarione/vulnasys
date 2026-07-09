import { colors } from "../theme/tokens";

export default function DonutChart({ severity }) {
  const total =
    severity.Critical +
    severity.High +
    severity.Medium +
    severity.Low;

  if (total === 0) {
    return <div style={{ color: colors.textMuted }}>No data</div>;
  }

  const data = [
    { value: severity.Critical, color: colors.critical },
    { value: severity.High, color: colors.high },
    { value: severity.Medium, color: colors.medium },
    { value: severity.Low, color: colors.low },
  ];

  let cumulative = 0;

  return (
    <svg width="180" height="180" viewBox="0 0 36 36">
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
