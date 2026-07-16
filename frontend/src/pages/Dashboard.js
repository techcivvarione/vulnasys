import { useEffect, useState, useCallback, useRef } from "react";
import DashboardLayout from "../layouts/DashboardLayout";
import Panel from "../components/Panel";
import DonutChart from "../components/DonutChart";
import TrendChart from "../components/TrendChart";
import { colors, spacing, radius } from "../theme/tokens";
import {
  fetchExecutiveOverview,
  fetchMyWork,
  fetchTeamDashboard,
  exportDashboard,
} from "../api/dashboard";

const ELEVATED_ROLES = ["Admin", "Team Lead"];
const FILTER_DEBOUNCE_MS = 400;

const SEVERITY_COLOR = {
  Critical: colors.critical,
  High: colors.high,
  Medium: colors.medium,
  Low: colors.low,
  Info: colors.info,
};

export default function Dashboard({ user, setUser }) {
  const isElevated = ELEVATED_ROLES.includes(user?.role);

  const [tab, setTab] = useState(isElevated ? "executive" : "my-work");
  const [days, setDays] = useState(30);

  // Raw (per-keystroke) input state, separate from the debounced values
  // actually sent to the API -- QA fix: typing in these fields previously
  // fired one network request per keystroke and blanked the whole page.
  const [clientNameInput, setClientNameInput] = useState("");
  const [engagementTypeInput, setEngagementTypeInput] = useState("");
  const [clientName, setClientName] = useState("");
  const [engagementType, setEngagementType] = useState("");
  const [severity, setSeverity] = useState("");

  const [data, setData] = useState(null);
  const [refreshing, setRefreshing] = useState(false);
  const [exporting, setExporting] = useState(false);
  const requestId = useRef(0);

  const tabs = isElevated
    ? [
        { key: "executive", label: "Executive Overview" },
        { key: "my-work", label: "My Work" },
        { key: "team", label: "Team Dashboard" },
      ]
    : [{ key: "my-work", label: "My Work" }];

  // Debounce the free-text filters before they reach the API.
  useEffect(() => {
    const t = setTimeout(() => setClientName(clientNameInput), FILTER_DEBOUNCE_MS);
    return () => clearTimeout(t);
  }, [clientNameInput]);

  useEffect(() => {
    const t = setTimeout(() => setEngagementType(engagementTypeInput), FILTER_DEBOUNCE_MS);
    return () => clearTimeout(t);
  }, [engagementTypeInput]);

  // Full skeleton only on first load / tab switch -- not on every filter
  // change (QA fix: previously the whole page blanked to a skeleton on
  // every filter tweak, which was jarring and hid perfectly good data).
  useEffect(() => {
    setData(null);
  }, [tab]);

  const load = useCallback(() => {
    const thisRequest = ++requestId.current;
    setRefreshing(true);

    const finish = (result) => {
      // Ignore out-of-order responses (e.g. a slow request that resolves
      // after a newer one already landed).
      if (thisRequest !== requestId.current) return;
      setData(result);
      setRefreshing(false);
    };

    if (tab === "executive") {
      fetchExecutiveOverview({
        days,
        client_name: clientName || undefined,
        engagement_type: engagementType || undefined,
      })
        .then(finish)
        .catch(() => finish(false));
    } else if (tab === "team") {
      fetchTeamDashboard({ days }).then(finish).catch(() => finish(false));
    } else {
      fetchMyWork({ days, severity: severity || undefined })
        .then(finish)
        .catch(() => finish(false));
    }
  }, [tab, days, clientName, engagementType, severity]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleExport() {
    setExporting(true);
    try {
      await exportDashboard(tab === "executive" ? "executive" : "my-work");
    } catch {
      // Silent -- export is a convenience action, not a critical path.
    } finally {
      setExporting(false);
    }
  }

  return (
    <DashboardLayout user={user} setUser={setUser}>
      <ResponsiveStyles />

      <div
        style={{
          display: "flex",
          alignItems: "baseline",
          justifyContent: "space-between",
          flexWrap: "wrap",
          gap: spacing.sm,
          marginBottom: spacing.xs,
        }}
      >
        <h1 style={{ margin: 0 }}>Dashboard</h1>
        <div style={{ color: colors.textMuted }}>
          Logged in as {user?.username} ({user?.role})
        </div>
      </div>

      <TabBar tabs={tabs} active={tab} onChange={setTab} />

      <FilterBar
        tab={tab}
        days={days}
        setDays={setDays}
        clientNameInput={clientNameInput}
        setClientNameInput={setClientNameInput}
        engagementTypeInput={engagementTypeInput}
        setEngagementTypeInput={setEngagementTypeInput}
        severity={severity}
        setSeverity={setSeverity}
        onExport={tab !== "team" ? handleExport : null}
        exporting={exporting}
        refreshing={refreshing && data !== null}
      />

      {data === null && <LoadingState tab={tab} />}

      {data === false && (
        <Panel title="Dashboard">
          <div style={{ color: colors.textMuted, marginBottom: spacing.md }}>
            Unable to load dashboard data. This may be a temporary network or
            server issue.
          </div>
          <button
            onClick={load}
            style={{
              background: "transparent",
              border: `1px solid ${colors.goldSoft}`,
              color: colors.gold,
              borderRadius: radius.sm,
              padding: "6px 14px",
              fontSize: 13,
              fontWeight: 600,
              cursor: "pointer",
            }}
          >
            Retry
          </button>
        </Panel>
      )}

      {data && (
        <div
          aria-live="polite"
          style={{
            opacity: refreshing ? 0.6 : 1,
            transition: "opacity 0.15s ease",
          }}
        >
          {tab === "executive" && <ExecutiveOverview data={data} />}
          {tab === "my-work" && <MyWork data={data} />}
          {tab === "team" && <TeamDashboard data={data} />}
        </div>
      )}
    </DashboardLayout>
  );
}

/* ==================== TAB BAR / FILTERS ==================== */

function TabBar({ tabs, active, onChange }) {
  if (tabs.length <= 1) return <div style={{ height: spacing.md }} />;
  return (
    <div
      role="tablist"
      aria-label="Dashboard views"
      style={{
        display: "flex",
        gap: spacing.xs,
        marginBottom: spacing.md,
        borderBottom: `1px solid ${colors.border}`,
        flexWrap: "wrap",
      }}
    >
      {tabs.map((t) => (
        <button
          key={t.key}
          role="tab"
          aria-selected={active === t.key}
          aria-controls={`dashboard-panel-${t.key}`}
          id={`dashboard-tab-${t.key}`}
          onClick={() => onChange(t.key)}
          style={{
            background: "none",
            border: "none",
            borderBottom:
              active === t.key ? `2px solid ${colors.gold}` : "2px solid transparent",
            color: active === t.key ? colors.gold : colors.textMuted,
            padding: `${spacing.sm}px ${spacing.md}px`,
            fontSize: 13,
            fontWeight: 600,
            letterSpacing: 0.4,
            textTransform: "uppercase",
            cursor: "pointer",
          }}
        >
          {t.label}
        </button>
      ))}
    </div>
  );
}

function FilterBar({
  tab,
  days,
  setDays,
  clientNameInput,
  setClientNameInput,
  engagementTypeInput,
  setEngagementTypeInput,
  severity,
  setSeverity,
  onExport,
  exporting,
  refreshing,
}) {
  const inputStyle = {
    background: colors.panel,
    border: `1px solid ${colors.border}`,
    borderRadius: radius.sm,
    color: colors.text,
    padding: "6px 10px",
    fontSize: 13,
  };

  return (
    <div
      className="vulnasys-filterbar"
      style={{
        display: "flex",
        alignItems: "center",
        gap: spacing.sm,
        flexWrap: "wrap",
        marginBottom: spacing.lg,
      }}
    >
      <label htmlFor="dashboard-days-filter" style={visuallyHidden}>
        Date range
      </label>
      <select
        id="dashboard-days-filter"
        value={days}
        onChange={(e) => setDays(Number(e.target.value))}
        style={inputStyle}
      >
        <option value={7}>Last 7 days</option>
        <option value={30}>Last 30 days</option>
        <option value={90}>Last 90 days</option>
      </select>

      {tab === "executive" && (
        <>
          <label htmlFor="dashboard-client-filter" style={visuallyHidden}>
            Filter by client name
          </label>
          <input
            id="dashboard-client-filter"
            placeholder="Filter by client name"
            value={clientNameInput}
            onChange={(e) => setClientNameInput(e.target.value)}
            style={{ ...inputStyle, width: 180 }}
          />
          <label htmlFor="dashboard-engagement-filter" style={visuallyHidden}>
            Filter by engagement type
          </label>
          <input
            id="dashboard-engagement-filter"
            placeholder="Engagement type"
            value={engagementTypeInput}
            onChange={(e) => setEngagementTypeInput(e.target.value)}
            style={{ ...inputStyle, width: 160 }}
          />
        </>
      )}

      {tab === "my-work" && (
        <>
          <label htmlFor="dashboard-severity-filter" style={visuallyHidden}>
            Filter by severity
          </label>
          <select
            id="dashboard-severity-filter"
            value={severity}
            onChange={(e) => setSeverity(e.target.value)}
            style={inputStyle}
          >
            <option value="">All severities</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
            <option value="Info">Info</option>
          </select>
        </>
      )}

      {refreshing && (
        <span style={{ fontSize: 12, color: colors.textMuted }}>Refreshing…</span>
      )}

      {onExport && (
        <button
          onClick={onExport}
          disabled={exporting}
          style={{
            marginLeft: "auto",
            background: "transparent",
            border: `1px solid ${colors.goldSoft}`,
            color: colors.gold,
            borderRadius: radius.sm,
            padding: "6px 14px",
            fontSize: 13,
            fontWeight: 600,
            cursor: exporting ? "default" : "pointer",
            opacity: exporting ? 0.6 : 1,
          }}
        >
          {exporting ? "Exporting..." : "Export CSV"}
        </button>
      )}
    </div>
  );
}

/* ==================== EXECUTIVE OVERVIEW ==================== */

function ExecutiveOverview({ data }) {
  const { kpis, severity_breakdown_open, severity_trend, heuristic_risk_score } = data;

  const trendPoints = severity_trend.map(
    (d) => d.Critical + d.High + d.Medium + d.Low + d.Info
  );

  return (
    <div id="dashboard-panel-executive" role="tabpanel" aria-labelledby="dashboard-tab-executive">
      <div className="vulnasys-grid-5" style={{ marginBottom: spacing.lg }}>
        <KpiCard label="Risk Score" value={`${heuristic_risk_score}/100`} color={colors.gold} />
        <KpiCard label="Active Engagements" value={kpis.active_engagements} color={colors.text} />
        <KpiCard label="Open Critical" value={kpis.open_critical_findings} color={colors.critical} />
        <KpiCard label="Open High" value={kpis.open_high_findings} color={colors.high} />
        <KpiCard label="MTTR (days)" value={kpis.mttr_days ?? "—"} color={colors.text} />
      </div>

      <div className="vulnasys-grid-2-1">
        <Panel title="Findings Trend & Severity Mix">
          <div className="vulnasys-chart-row">
            <DonutChart severity={severity_breakdown_open} />
            <TrendChart points={trendPoints} />
          </div>
        </Panel>

        <Panel title="Risk Summary (deterministic, not AI-generated)">
          <div style={{ color: colors.textMuted, lineHeight: 1.6 }}>{data.summary_narrative}</div>
        </Panel>
      </div>

      <Spacer />

      <div className="vulnasys-grid-1-1">
        <Panel title="Status Funnel">
          <BarList entries={Object.entries(data.status_funnel)} colorFor={() => colors.gold} />
        </Panel>

        <Panel title="Risk by Client">
          {data.risk_by_client.length === 0 ? (
            <EmptyState text="No open findings yet." />
          ) : (
            data.risk_by_client.map((r) => (
              <RowLine
                key={r.client_name}
                left={r.client_name}
                right={`${r.heuristic_risk_score}/100 · ${r.open_findings} open`}
              />
            ))
          )}
        </Panel>
      </div>

      <Spacer />

      <div className="vulnasys-grid-1-1">
        <Panel title="Top Risky Assets">
          {data.top_risky_assets.length === 0 ? (
            <EmptyState text="No open findings on any asset yet." />
          ) : (
            data.top_risky_assets.map((a) => (
              <RowLine
                key={a.asset_id}
                left={`${a.asset_name} (${a.project_name})`}
                right={`${a.heuristic_risk_score}/100 · ${a.open_findings} open`}
              />
            ))
          )}
        </Panel>

        <Panel title="Engagements Ending Within 7 Days">
          {data.engagements_ending_soon.length === 0 ? (
            <EmptyState text="Nothing ending this week." />
          ) : (
            data.engagements_ending_soon.map((p) => (
              <RowLine key={p.id} left={`${p.name} (${p.client_name})`} right={p.end_date} />
            ))
          )}
        </Panel>
      </div>

      <Spacer />

      <Panel title="Top Open Critical Findings">
        {data.top_open_critical_findings.length === 0 ? (
          <EmptyState text="No open critical findings." />
        ) : (
          data.top_open_critical_findings.map((f) => (
            <FindingRow
              key={f.id}
              label={`${f.title} — ${f.asset_name} (${f.client_name})`}
              severity="Critical"
              meta={`${f.age_days}d old · created by ${f.owner_username || "unknown"}`}
            />
          ))
        )}
      </Panel>
    </div>
  );
}

/* ==================== MY WORK ==================== */

function MyWork({ data }) {
  const { severity_breakdown_open } = data;
  const burndownPoints = data.burndown.map((d) => d.closed);

  return (
    <div id="dashboard-panel-my-work" role="tabpanel" aria-labelledby="dashboard-tab-my-work">
      <div className="vulnasys-grid-4" style={{ marginBottom: spacing.lg }}>
        <KpiCard label="Assigned Assets" value={data.assigned_assets_count} color={colors.text} />
        <KpiCard label="Open Findings" value={data.total_open_findings} color={colors.gold} />
        <KpiCard label="Critical" value={severity_breakdown_open.Critical} color={colors.critical} />
        <KpiCard label="High" value={severity_breakdown_open.High} color={colors.high} />
      </div>

      <div className="vulnasys-grid-2-1">
        <Panel title="My Burndown & Severity Mix">
          <div className="vulnasys-chart-row">
            <DonutChart severity={severity_breakdown_open} />
            <TrendChart points={burndownPoints} />
          </div>
        </Panel>

        <Panel title="Work Summary (deterministic, not AI-generated)">
          <div style={{ color: colors.textMuted, lineHeight: 1.6 }}>{data.summary_narrative}</div>
        </Panel>
      </div>

      <Spacer />

      <Panel title="My Projects">
        {data.my_projects.length === 0 ? (
          <EmptyState text="No assigned assets yet -- ask your Team Lead to assign you to an asset." />
        ) : (
          data.my_projects.map((p) => (
            <RowLine
              key={p.id}
              left={`${p.name} (${p.client_name})`}
              right={p.end_date || "no end date"}
            />
          ))
        )}
      </Panel>

      <Spacer />

      <Panel title="My Findings">
        {data.my_findings.length === 0 ? (
          <EmptyState text="No findings assigned to you yet." />
        ) : (
          data.my_findings.map((f) => (
            <FindingRow
              key={f.id}
              label={`${f.title} — ${f.asset_name || "?"} (${f.project_name || "?"})`}
              severity={f.severity}
              meta={`${f.status} · ${f.age_days}d old`}
            />
          ))
        )}
      </Panel>
    </div>
  );
}

/* ==================== TEAM DASHBOARD ==================== */

function TeamDashboard({ data }) {
  return (
    <div id="dashboard-panel-team" role="tabpanel" aria-labelledby="dashboard-tab-team">
      <div className="vulnasys-grid-1-1">
        <Panel title="Engagement Status Board">
          <BarList entries={Object.entries(data.engagement_status_board)} colorFor={() => colors.gold} />
        </Panel>

        <Panel title="Bottleneck Flags">
          {data.bottleneck_flags.length === 0 ? (
            <EmptyState text="No one is significantly over the team average." />
          ) : (
            data.bottleneck_flags.map((b) => (
              <RowLine
                key={b.user_id}
                left={b.username}
                right={`${b.open_findings_count} open (avg ${b.team_average_open_findings})`}
              />
            ))
          )}
        </Panel>
      </div>

      <Spacer />

      <Panel title="Team Roster">
        {data.roster.length === 0 ? (
          <EmptyState text="No users found." />
        ) : (
          data.roster.map((r) => (
            <RowLine
              key={r.user_id}
              left={`${r.username} (${r.role})`}
              right={`${r.assigned_assets_count} assets · ${r.open_findings_count} open · ${r.findings_created_count} created`}
            />
          ))
        )}
      </Panel>
    </div>
  );
}

/* ==================== SHARED PIECES ==================== */

function KpiCard({ label, value, color }) {
  return (
    <Panel>
      <div style={{ color: colors.textMuted, fontSize: 12 }}>{label}</div>
      <div style={{ fontSize: 28, fontWeight: 700, color }}>{value}</div>
    </Panel>
  );
}

function RowLine({ left, right }) {
  return (
    <div
      style={{
        display: "flex",
        justifyContent: "space-between",
        gap: spacing.md,
        padding: "10px 0",
        borderBottom: `1px solid ${colors.border}`,
        fontSize: 13,
      }}
    >
      <span>{left}</span>
      <span style={{ color: colors.textMuted }}>{right}</span>
    </div>
  );
}

function BarList({ entries, colorFor }) {
  const max = Math.max(...entries.map(([, v]) => v), 1);
  if (entries.every(([, v]) => v === 0)) {
    return <EmptyState text="No data yet." />;
  }
  return (
    <div>
      {entries.map(([label, value]) => (
        <div key={label} style={{ marginBottom: spacing.sm }}>
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              fontSize: 12,
              color: colors.textMuted,
              marginBottom: 4,
            }}
          >
            <span>{label}</span>
            <span>{value}</span>
          </div>
          <div style={{ background: colors.bg, borderRadius: 4, height: 6 }}>
            <div
              style={{
                width: `${(value / max) * 100}%`,
                background: colorFor(label),
                height: 6,
                borderRadius: 4,
              }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}

function FindingRow({ label, severity, meta }) {
  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        padding: "10px 0",
        borderBottom: `1px solid ${colors.border}`,
      }}
    >
      <span
        aria-hidden="true"
        style={{
          width: 8,
          height: 8,
          borderRadius: "50%",
          backgroundColor: SEVERITY_COLOR[severity] || colors.textMuted,
          marginRight: 10,
          flexShrink: 0,
        }}
      />
      <div style={{ flex: 1 }}>{label}</div>
      <div style={{ color: colors.textMuted, fontSize: 12, textAlign: "right" }}>
        {meta || severity}
      </div>
    </div>
  );
}

function EmptyState({ text }) {
  return (
    <div style={{ padding: spacing.lg, color: colors.textMuted, textAlign: "center" }}>
      {text}
    </div>
  );
}

function Spacer() {
  return <div style={{ height: spacing.lg }} />;
}

/* ==================== LOADING ==================== */

function LoadingState({ tab }) {
  const kpiCount = tab === "executive" ? 5 : tab === "my-work" ? 4 : 0;
  return (
    <>
      {kpiCount > 0 && (
        <div
          className={kpiCount === 5 ? "vulnasys-grid-5" : "vulnasys-grid-4"}
          style={{ marginBottom: spacing.lg }}
        >
          {Array.from({ length: kpiCount }).map((_, i) => (
            <Panel key={i}>
              <SkeletonBlock width={80} height={12} />
              <SkeletonBlock width={60} height={28} style={{ marginTop: 10 }} />
            </Panel>
          ))}
        </div>
      )}
      <div className="vulnasys-grid-2-1">
        <Panel>
          <SkeletonBlock width="100%" height={220} />
        </Panel>
        <Panel>
          <SkeletonBlock width="100%" height={220} />
        </Panel>
      </div>
    </>
  );
}

function SkeletonBlock({ width, height, style }) {
  return (
    <div
      style={{
        width,
        height,
        borderRadius: 6,
        background: "linear-gradient(90deg, #151515 25%, #1f1f1f 37%, #151515 63%)",
        backgroundSize: "400% 100%",
        animation: "skeleton 1.4s ease infinite",
        ...style,
      }}
    />
  );
}

/* ==================== ACCESSIBILITY HELPER ==================== */

const visuallyHidden = {
  position: "absolute",
  width: 1,
  height: 1,
  padding: 0,
  margin: -1,
  overflow: "hidden",
  clip: "rect(0, 0, 0, 0)",
  whiteSpace: "nowrap",
  border: 0,
};

/* ==================== RESPONSIVE / ANIMATION STYLES ==================== */

function ResponsiveStyles() {
  return (
    <style>{`
      .vulnasys-grid-5 {
        display: grid;
        grid-template-columns: repeat(5, 1fr);
        gap: ${spacing.md}px;
      }
      .vulnasys-grid-4 {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: ${spacing.md}px;
      }
      .vulnasys-grid-2-1 {
        display: grid;
        grid-template-columns: 2fr 1fr;
        gap: ${spacing.lg}px;
      }
      .vulnasys-grid-1-1 {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: ${spacing.lg}px;
      }
      .vulnasys-chart-row {
        display: grid;
        grid-template-columns: 180px 1fr;
        gap: ${spacing.lg}px;
        align-items: center;
      }

      @media (max-width: 900px) {
        .vulnasys-grid-5,
        .vulnasys-grid-4 {
          grid-template-columns: repeat(2, 1fr);
        }
      }

      @media (max-width: 660px) {
        .vulnasys-grid-5,
        .vulnasys-grid-4,
        .vulnasys-grid-2-1,
        .vulnasys-grid-1-1 {
          grid-template-columns: 1fr;
        }
        .vulnasys-chart-row {
          grid-template-columns: 1fr;
        }
        .vulnasys-filterbar {
          flex-direction: column;
          align-items: stretch;
        }
        .vulnasys-filterbar > * {
          margin-left: 0 !important;
        }
      }

      @keyframes skeleton {
        0% { background-position: 100% 50%; }
        100% { background-position: 0 50%; }
      }
    `}</style>
  );
}
