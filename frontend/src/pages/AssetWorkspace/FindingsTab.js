import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import Panel from "../../components/Panel";
import { colors, spacing } from "../../theme/tokens";
import { fetchFindingsPlaceholder } from "../../api/assets/findings";
import { ghostButtonStyle, ErrorState, LoadingState } from "./shared";

export default function FindingsTab({ asset }) {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);

  const load = useCallback(() => {
    setError(false);
    fetchFindingsPlaceholder(asset.id).then(setData).catch(() => setError(true));
  }, [asset.id]);

  useEffect(() => { load(); }, [load]);

  if (error) {
    return <Panel title="Findings"><ErrorState onRetry={load} /></Panel>;
  }
  if (!data) {
    return <Panel title="Findings"><LoadingState /></Panel>;
  }

  return (
    <Panel title="Findings">
      <div style={{ color: colors.textMuted, fontSize: 13, marginBottom: spacing.md }}>
        {data.message}
      </div>
      <button style={ghostButtonStyle} onClick={() => navigate(`/assets/${asset.id}/findings`)}>
        Open Findings for this Asset &rarr;
      </button>
    </Panel>
  );
}
