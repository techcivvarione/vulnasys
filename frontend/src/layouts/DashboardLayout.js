import Sidebar from "../components/Sidebar";
import Header from "../components/Header";
import { colors, spacing } from "../theme/tokens";

export default function DashboardLayout({ children, user, setUser }) {
  return (
    <div
  style={{
    display: "flex",
    minHeight: "100vh",
    position: "relative",
    background: `
  radial-gradient(circle at top, rgba(212,175,55,0.05), transparent 45%),
  var(--bg-main)
`,
    color: "var(--text-main)",
    overflow: "hidden",
  }}
>
      {/* grain overlay */}
      <div
        style={{
          pointerEvents: "none",
          position: "absolute",
          inset: 0,
          backgroundImage:
            "url('data:image/svg+xml;utf8,<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"120\" height=\"120\"><filter id=\"n\"><feTurbulence type=\"fractalNoise\" baseFrequency=\"0.8\" numOctaves=\"4\" stitchTiles=\"stitch\"/></filter><rect width=\"120\" height=\"120\" filter=\"url(%23n)\" opacity=\"0.035\"/></svg>')",
          mixBlendMode: "overlay",
          zIndex: 0,
        }}
      />

      <Sidebar />

      <div
        style={{
          flex: 1,
          display: "flex",
          flexDirection: "column",
          position: "relative",
          zIndex: 1,
        }}
      >
        {/* 🔑 PASS PROPS */}
        <Header user={user} setUser={setUser} />

        <main
          style={{
            padding: spacing.lg,
            flex: 1,
          }}
        >
          {children}
        </main>
      </div>
    </div>
  );
}
