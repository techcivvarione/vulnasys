import { useCallback, useEffect, useState } from "react";
import Panel from "../../components/Panel";
import { colors, spacing, radius } from "../../theme/tokens";
import { fetchRiskScore } from "../../api/assets/risk";
import { LoadingState, ErrorState } from "./shared";

function scoreTone(score) {
  if (score >= 70) return colors.critical;
  if (score >= 40) return colors.high;
  if (score >= 15) return colors.medium;
  return colors.low;
}

export default function RiskScoreTab({ asset }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);

  const load = useCallback(() => {
    setError(false);
    fetchRiskScore(asset.id).then(setData).catch(() => setError(true));
  }, [asset.id]);

  useEffect(() => { load(); }, [load]);

  if (error) {
    return <Panel title="Risk Score"><ErrorState onRetry={load} /></Panel>;
  }
  if (!data) {
    return <Panel title="Risk Score"><LoadingState /></Panel>;
  }

  return (
    <Panel title="Risk Score">
      <div style={{ color: colors.textMuted, fontSize: 12, marginBottom: spacing.md }}>
        Deterministic, formula-based score — not AI. Recomputed from business criticality, open services,
        authentication posture, scope/environment exposure, and evidence on file.
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: spacing.lg, marginBottom: spacing.lg }}>
        <div
          style={{
            width: 96, height: 96, borderRadius: "50%",
            border: `4px solid ${scoreTone(data.score)}`,
            display: "flex", alignItems: "center", justifyContent: "center",
            fontSize: 28, fontWeight: 700, color: scoreTone(data.score),
          }}
        >
          {data.score}
        </div>
        <div style={{ color: colors.textMuted, fontSize: 13 }}>out of 100</div>
      </div>

      <div style={{ display: "grid", gap: spacing.sm }}>
        {data.factors.map((f) => (
          <div key={f.factor} className="aw-card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div>
              <div style={{ fontSize: 13, textTransform: "capitalize" }}>{f.factor.replace(/_/g, " ")}</div>
              <div style={{ fontSize: 12, color: colors.textMuted }}>{f.detail}</div>
            </div>
            <div
              style={{
                fontSize: 15, fontWeight: 700, color: colors.gold, minWidth: 40, textAlign: "right",
                borderRadius: radius.sm,
              }}
            >
              +{f.points}
            </div>
          </div>
        ))}
      </div>
    </Panel>
  );
}
