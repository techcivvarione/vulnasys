/*
 * Shared style constants and small presentational components used across
 * every Asset Workspace tab. Pulled into one file -- rather than
 * duplicated per tab the way ProjectDetail.js's button styles are
 * duplicated inline -- specifically because Module 4's own standing rule
 * is "avoid God files / favor composition"; 12 tab files each redefining
 * the same button styles would work against that.
 */
import { colors, spacing, radius } from "../../theme/tokens";

export const ASSET_FULL_ACCESS_ROLES = ["Admin", "Team Lead"];

export const primaryButtonStyle = {
  background: "transparent",
  border: `1px solid ${colors.goldSoft}`,
  color: colors.gold,
  borderRadius: radius.sm,
  padding: "8px 16px",
  fontSize: 13,
  fontWeight: 600,
  cursor: "pointer",
};

export const dangerButtonStyle = {
  ...primaryButtonStyle,
  border: "1px solid rgba(255,77,79,0.4)",
  color: colors.critical,
};

export const ghostButtonStyle = {
  background: "transparent",
  border: `1px solid ${colors.border}`,
  color: colors.textMuted,
  borderRadius: radius.sm,
  padding: "6px 12px",
  fontSize: 12,
  cursor: "pointer",
};

export const inputStyle = {
  background: "rgba(255,255,255,0.02)",
  border: `1px solid ${colors.border}`,
  borderRadius: radius.sm,
  color: colors.text,
  padding: "8px 10px",
  fontSize: 13,
};

export function LoadingState() {
  return <div style={{ color: colors.textMuted, padding: spacing.md }}>Loading...</div>;
}

export function ErrorState({ onRetry }) {
  return (
    <div style={{ color: colors.textMuted, padding: spacing.md }}>
      Unable to load this data. This may be a temporary network or server issue.
      {onRetry && (
        <div style={{ marginTop: spacing.sm }}>
          <button style={ghostButtonStyle} onClick={onRetry}>Retry</button>
        </div>
      )}
    </div>
  );
}

export function EmptyState({ children }) {
  return <div style={{ color: colors.textMuted, padding: spacing.md, fontSize: 13 }}>{children}</div>;
}

export function Pill({ children, tone = "muted" }) {
  const toneColor = {
    muted: colors.textMuted,
    gold: colors.gold,
    critical: colors.critical,
    high: colors.high,
    medium: colors.medium,
    low: colors.low,
    info: colors.info,
  }[tone] || colors.textMuted;

  return (
    <span
      style={{
        display: "inline-block",
        padding: "2px 8px",
        borderRadius: 999,
        fontSize: 11,
        fontWeight: 600,
        letterSpacing: 0.3,
        textTransform: "uppercase",
        color: toneColor,
        border: `1px solid ${toneColor}`,
      }}
    >
      {children}
    </span>
  );
}

export function criticalityTone(level) {
  return { Critical: "critical", High: "high", Medium: "medium", Low: "low" }[level] || "muted";
}

export function WorkspaceStyles() {
  return (
    <style>{`
      .aw-tabs {
        display: flex;
        gap: ${spacing.sm}px;
        border-bottom: 1px solid ${colors.border};
        flex-wrap: wrap;
      }
      .aw-tab {
        background: transparent;
        border: none;
        color: ${colors.textMuted};
        padding: 8px 4px;
        margin-right: ${spacing.md}px;
        font-size: 13px;
        cursor: pointer;
        border-bottom: 2px solid transparent;
      }
      .aw-tab.active {
        color: ${colors.gold};
        border-bottom-color: ${colors.gold};
      }
      .aw-tab:focus-visible {
        outline: 1px solid ${colors.gold};
      }
      .aw-table-wrap { overflow-x: auto; }
      .aw-table { width: 100%; border-collapse: collapse; font-size: 13px; }
      .aw-table th {
        text-align: left;
        color: ${colors.textMuted};
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 0.4px;
        padding: 8px 10px;
        border-bottom: 1px solid ${colors.border};
        white-space: nowrap;
      }
      .aw-table td {
        padding: 10px;
        border-bottom: 1px solid ${colors.border};
        vertical-align: middle;
      }
      .aw-stats-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: ${spacing.md}px;
      }
      .aw-stat-card {
        border: 1px solid ${colors.border};
        border-radius: ${radius.sm}px;
        padding: ${spacing.md}px;
        background: rgba(255,255,255,0.02);
      }
      .aw-stat-value { font-size: 22px; font-weight: 700; color: ${colors.gold}; }
      .aw-stat-label { font-size: 11px; color: ${colors.textMuted}; text-transform: uppercase; letter-spacing: 0.4px; }
      .aw-card {
        border: 1px solid ${colors.border};
        border-radius: ${radius.sm}px;
        padding: ${spacing.md}px;
        background: rgba(255,255,255,0.02);
        margin-bottom: ${spacing.sm}px;
      }
      @media (max-width: 900px) {
        .aw-stats-grid { grid-template-columns: repeat(2, 1fr); }
      }
      @media (max-width: 660px) {
        .aw-stats-grid { grid-template-columns: 1fr; }
      }
      @media (max-width: 700px) {
        .aw-table th:nth-child(n+4), .aw-table td:nth-child(n+4) { display: none; }
      }
    `}</style>
  );
}
