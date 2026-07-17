import { useCallback, useEffect, useState } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import DashboardLayout from "../../layouts/DashboardLayout";
import Panel from "../../components/Panel";
import { colors, spacing } from "../../theme/tokens";
import { fetchAsset, fetchAssetOverview } from "../../api/assets/core";
import {
  ASSET_FULL_ACCESS_ROLES,
  WorkspaceStyles,
  Pill,
  criticalityTone,
  ghostButtonStyle,
} from "./shared";

import OverviewTab from "./OverviewTab";
import TechnologiesTab from "./TechnologiesTab";
import ServicesTab from "./ServicesTab";
import EndpointsTab from "./EndpointsTab";
import ParametersTab from "./ParametersTab";
import AuthenticationTab from "./AuthenticationTab";
import ScreenshotsTab from "./ScreenshotsTab";
import EvidenceTab from "./EvidenceTab";
import NotesTab from "./NotesTab";
import TimelineTab from "./TimelineTab";
import RiskScoreTab from "./RiskScoreTab";
import FindingsTab from "./FindingsTab";

const TABS = [
  { key: "overview", label: "Overview", Component: OverviewTab },
  { key: "technologies", label: "Technologies", Component: TechnologiesTab },
  { key: "services", label: "Services", Component: ServicesTab },
  { key: "endpoints", label: "Endpoints", Component: EndpointsTab },
  { key: "parameters", label: "Parameters", Component: ParametersTab },
  { key: "authentication", label: "Authentication", Component: AuthenticationTab },
  { key: "screenshots", label: "Screenshots", Component: ScreenshotsTab },
  { key: "evidence", label: "Evidence", Component: EvidenceTab },
  { key: "notes", label: "Notes", Component: NotesTab },
  { key: "timeline", label: "Timeline", Component: TimelineTab },
  { key: "activity", label: "Activity", Component: TimelineTab },
  { key: "risk", label: "Risk Score", Component: RiskScoreTab },
  { key: "findings", label: "Findings", Component: FindingsTab },
];

export default function AssetWorkspace({ user, setUser }) {
  const { assetId } = useParams();
  const navigate = useNavigate();
  const isElevated = ASSET_FULL_ACCESS_ROLES.includes(user?.role);

  const [asset, setAsset] = useState(null);
  const [overview, setOverview] = useState(null);
  const [notFound, setNotFound] = useState(false);
  const [forbidden, setForbidden] = useState(false);
  const [error, setError] = useState(false);
  const [tab, setTab] = useState("overview");

  const load = useCallback(() => {
    setError(false);
    setNotFound(false);
    setForbidden(false);
    Promise.all([fetchAsset(assetId), fetchAssetOverview(assetId)])
      .then(([assetData, overviewData]) => {
        setAsset(assetData);
        setOverview(overviewData);
      })
      .catch((err) => {
        const status = err?.response?.status;
        if (status === 404) setNotFound(true);
        else if (status === 403) setForbidden(true);
        else setError(true);
      });
  }, [assetId]);

  useEffect(() => {
    setAsset(null);
    setOverview(null);
    setTab("overview");
    load();
  }, [load]);

  function handleTabKeyDown(e, index) {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    e.preventDefault();
    const delta = e.key === "ArrowRight" ? 1 : -1;
    const nextIndex = (index + delta + TABS.length) % TABS.length;
    setTab(TABS[nextIndex].key);
    document.getElementById(`aw-tab-${TABS[nextIndex].key}`)?.focus();
  }

  if (notFound) {
    return (
      <DashboardLayout user={user} setUser={setUser}>
        <Panel title="Asset Not Found">
          <div style={{ color: colors.textMuted, marginBottom: spacing.md }}>
            This asset does not exist.
          </div>
          <Link to="/" style={{ color: colors.gold }}>&larr; Back</Link>
        </Panel>
      </DashboardLayout>
    );
  }

  if (forbidden) {
    return (
      <DashboardLayout user={user} setUser={setUser}>
        <Panel title="Asset">
          <div style={{ color: colors.textMuted, marginBottom: spacing.md }}>
            You are not assigned to this asset.
          </div>
          <Link to="/" style={{ color: colors.gold }}>&larr; Back</Link>
        </Panel>
      </DashboardLayout>
    );
  }

  if (error) {
    return (
      <DashboardLayout user={user} setUser={setUser}>
        <Panel title="Asset">
          <div style={{ color: colors.textMuted, marginBottom: spacing.md }}>
            Unable to load this asset. This may be a temporary network or server issue.
          </div>
          <button onClick={load} style={ghostButtonStyle}>Retry</button>
        </Panel>
      </DashboardLayout>
    );
  }

  if (!asset || !overview) {
    return (
      <DashboardLayout user={user} setUser={setUser}>
        <Panel title="Asset">
          <div style={{ color: colors.textMuted }}>Loading...</div>
        </Panel>
      </DashboardLayout>
    );
  }

  const ActiveTab = TABS.find((t) => t.key === tab)?.Component || OverviewTab;
  const activityMode = tab === "activity" ? "activity" : "timeline";

  return (
    <DashboardLayout user={user} setUser={setUser}>
      <WorkspaceStyles />

      <div style={{ marginBottom: spacing.sm }}>
        <button
          onClick={() => navigate(`/projects/${asset.project_id}/assets`)}
          style={{ ...ghostButtonStyle, border: "none", padding: 0, color: colors.textMuted }}
        >
          &larr; Back to Assets
        </button>
      </div>

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: spacing.md }}>
        <div>
          <h1 style={{ margin: 0 }}>{asset.name}</h1>
          <div style={{ display: "flex", gap: spacing.sm, alignItems: "center", marginTop: spacing.xs, flexWrap: "wrap" }}>
            <span style={{ color: colors.textMuted, fontSize: 13 }}>{asset.identifier}</span>
            <Pill tone={criticalityTone(overview.business_criticality)}>{overview.business_criticality}</Pill>
            <Pill tone="info">{overview.status}</Pill>
            <span style={{ color: colors.textMuted, fontSize: 13 }}>Risk Score: {overview.risk_score}</span>
          </div>
        </div>
        <button
          onClick={() => navigate(`/assets/${asset.id}/findings`)}
          style={ghostButtonStyle}
          title="Open the legacy Findings page for this asset"
        >
          View Findings &rarr;
        </button>
      </div>

      <div className="aw-tabs" role="tablist" aria-label="Asset workspace sections" style={{ margin: `${spacing.lg}px 0` }}>
        {TABS.map((t, index) => (
          <button
            key={t.key}
            id={`aw-tab-${t.key}`}
            role="tab"
            aria-selected={tab === t.key}
            tabIndex={tab === t.key ? 0 : -1}
            onClick={() => setTab(t.key)}
            onKeyDown={(e) => handleTabKeyDown(e, index)}
            className={tab === t.key ? "aw-tab active" : "aw-tab"}
          >
            {t.label}
          </button>
        ))}
      </div>

      <ActiveTab
        asset={asset}
        overview={overview}
        isElevated={isElevated}
        currentUser={user}
        onAssetChanged={load}
        mode={activityMode}
      />
    </DashboardLayout>
  );
}
