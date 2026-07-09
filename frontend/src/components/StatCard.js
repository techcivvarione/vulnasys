export default function StatCard({ title, value, accent }) {
  return (
    <div
      style={{
        backgroundColor: "#121212",
        border: "1px solid #1f1f1f",
        borderRadius: 10,
        padding: 20,
        minHeight: 110,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
      }}
    >
      <span
        style={{
          fontSize: 13,
          color: "#9a9a9a",
          textTransform: "uppercase",
          letterSpacing: 0.6,
        }}
      >
        {title}
      </span>

      <span
        style={{
          fontSize: 28,
          fontWeight: 600,
          color: accent || "#d4af37",
        }}
      >
        {value}
      </span>
    </div>
  );
}
