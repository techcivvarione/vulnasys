export default function SeverityDot({ level }) {
  const colors = {
    Critical: "#ff4d4f",
    High: "#ff9f43",
    Medium: "#feca57",
    Low: "#1dd1a1",
  };

  return (
    <span
      style={{
        display: "inline-block",
        width: 10,
        height: 10,
        borderRadius: "50%",
        backgroundColor: colors[level] || "#999",
        marginRight: 8,
      }}
    />
  );
}
