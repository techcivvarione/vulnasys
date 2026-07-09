import { useEffect, useState } from "react";
import DashboardLayout from "../layouts/DashboardLayout";
import Panel from "../components/Panel";
import DonutChart from "../components/DonutChart";
import TrendChart from "../components/TrendChart";
import { colors, spacing } from "../theme/tokens";
import { fetchDashboardSummary } from "../api/dashboard";

export default function Dashboard({ user, setUser }) {
  const [data, setData] = useState(null);

  useEffect(() => {
    fetchDashboardSummary().then(setData).catch(() => setData(false));
  }, []);

  /* ---------------- LOADING STATE ---------------- */

  if (data === null) {
    return (
      <DashboardLayout user={user} setUser={setUser}>
        <SkeletonDashboard />
      </DashboardLayout>
    );
  }

  /* ---------------- EMPTY / ERROR STATE ---------------- */

  if (data === false) {
    return (
      <DashboardLayout user={user} setUser={setUser}>
        <Panel title="Dashboard">
          <div style={{ color: colors.textMuted }}>
            Unable to load dashboard data. Please refresh.
          </div>
        </Panel>
      </DashboardLayout>
    );
  }

  const { severity, recent_findings, trend } = data;

  return (
    <DashboardLayout user={user} setUser={setUser}>
      <h1 style={{ marginBottom: spacing.xs }}>Dashboard</h1>

      <div style={{ color: "var(--text-muted)", marginBottom: spacing.lg }}>
  Logged in as {user?.username} ({user?.role?.name})
</div>

      {/* Severity Cards */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(4, 1fr)",
          gap: spacing.md,
          marginBottom: spacing.lg,
        }}
      >
        <StatCard label="Critical" value={severity.Critical} color={colors.critical} />
        <StatCard label="High" value={severity.High} color={colors.high} />
        <StatCard label="Medium" value={severity.Medium} color={colors.medium} />
        <StatCard label="Low" value={severity.Low} color={colors.low} />
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "2fr 1fr",
          gap: spacing.lg,
        }}
      >
        <Panel title="Vulnerability Overview">
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "180px 1fr",
              gap: spacing.lg,
              alignItems: "center",
            }}
          >
            <DonutChart severity={severity} />
            <TrendChart points={trend} />
          </div>
        </Panel>

        <Panel title="AI Insights">
          <div style={{ color: "var(--text-muted)" }}>
  <strong style={{ color: "var(--gold)" }}>
    {severity.Critical} critical findings
  </strong>{" "}
  require immediate attention.
</div>
        </Panel>
      </div>

      <div style={{ height: spacing.lg }} />

      <Panel title="Recent Findings">
        {recent_findings.length === 0 ? (
          <EmptyState text="No recent findings yet." />
        ) : (
          recent_findings.map((f) => (
            <FindingRow key={f.id} label={f.title} severity={f.severity} />
          ))
        )}
      </Panel>
    </DashboardLayout>
  );
}

/* ---------------- SKELETONS ---------------- */

function SkeletonDashboard() {
  return (
    <>
      <SkeletonBlock width={200} height={28} />
      <SkeletonBlock width={260} height={14} style={{ marginBottom: spacing.lg }} />

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(4, 1fr)",
          gap: spacing.md,
          marginBottom: spacing.lg,
        }}
      >
        {[1, 2, 3, 4].map((i) => (
          <SkeletonCard key={i} />
        ))}
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "2fr 1fr",
          gap: spacing.lg,
        }}
      >
        <SkeletonPanel height={260} />
        <SkeletonPanel height={260} />
      </div>

      <div style={{ height: spacing.lg }} />

      <SkeletonPanel height={200} />
    </>
  );
}

function SkeletonCard() {
  return (
    <Panel>
      <SkeletonBlock width={80} height={12} />
      <SkeletonBlock width={60} height={28} style={{ marginTop: 10 }} />
    </Panel>
  );
}

function SkeletonPanel({ height }) {
  return (
    <Panel>
      <SkeletonBlock width="100%" height={height} />
    </Panel>
  );
}

function SkeletonBlock({ width, height, style }) {
  return (
    <div
      style={{
        width,
        height,
        borderRadius: 6,
        background:
          "linear-gradient(90deg, #151515 25%, #1f1f1f 37%, #151515 63%)",
        backgroundSize: "400% 100%",
        animation: "skeleton 1.4s ease infinite",
        ...style,
      }}
    />
  );
}

/* ---------------- HELPERS ---------------- */

function StatCard({ label, value, color }) {
  return (
    <Panel>
      <div style={{ color: "var(--text-muted)", fontSize: 12 }}>{label}</div>
      <div style={{ fontSize: 30, fontWeight: 700, color }}>{value}</div>
    </Panel>
  );
}

function FindingRow({ label, severity }) {
  const map = {
    Critical: colors.critical,
    High: colors.high,
    Medium: colors.medium,
    Low: colors.low,
  };

  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        padding: "10px 0",
        borderBottom: "1px solid var(--border-main)",
      }}
    >
      <span
        style={{
          width: 8,
          height: 8,
          borderRadius: "50%",
          backgroundColor: map[severity],
          marginRight: 10,
        }}
      />
      <div style={{ flex: 1 }}>{label}</div>
      <div style={{ color: "var(--text-muted)" }}>{severity}</div>
    </div>
  );
}

function EmptyState({ text }) {
  return (
    <div
      style={{
        padding: spacing.lg,
        color: "var(--text-muted)",
        textAlign: "center",
      }}
    >
      {text}
    </div>
  );
}

/* ---------------- ANIMATION ---------------- */

const style = document.createElement("style");
style.innerHTML = `
@keyframes skeleton {
  0% { background-position: 100% 50%; }
  100% { background-position: 0 50%; }
}
`;
document.head.appendChild(style);
