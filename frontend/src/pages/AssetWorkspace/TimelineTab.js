import { useCallback, useEffect, useState } from "react";
import Panel from "../../components/Panel";
import { colors, spacing } from "../../theme/tokens";
import { fetchTimeline, fetchActivity } from "../../api/assets/timeline";
import { LoadingState, ErrorState, EmptyState } from "./shared";

const PAGE_SIZE = 50;

export default function TimelineTab({ asset, mode }) {
  const [items, setItems] = useState(null);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState(false);

  const fetcher = mode === "activity" ? fetchActivity : fetchTimeline;

  const load = useCallback(() => {
    setError(false);
    fetcher(asset.id, { limit: PAGE_SIZE })
      .then((res) => { setItems(res.data); setTotal(res.total); })
      .catch(() => setError(true));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [asset.id, mode]);

  useEffect(() => { load(); }, [load]);

  return (
    <Panel title={mode === "activity" ? "Activity" : "Timeline"}>
      {error && <ErrorState onRetry={load} />}
      {!error && items === null && <LoadingState />}
      {!error && items && items.length === 0 && <EmptyState>No activity recorded yet.</EmptyState>}
      {!error && items && items.length > 0 && (
        <>
          <div style={{ display: "grid", gap: spacing.xs }}>
            {items.map((e) => (
              <div key={e.id} style={{ display: "flex", justifyContent: "space-between", fontSize: 13, borderBottom: `1px solid ${colors.border}`, padding: "6px 0" }}>
                <span>
                  <span style={{ color: colors.text }}>{e.actor_username || "System"}</span>{" "}
                  <span style={{ color: colors.textMuted }}>{e.action}</span>
                </span>
                <span style={{ color: colors.textMuted }}>{new Date(e.created_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
          <div style={{ fontSize: 12, color: colors.textMuted, marginTop: spacing.sm }}>
            Showing {items.length} of {total} events.
          </div>
        </>
      )}
    </Panel>
  );
}
