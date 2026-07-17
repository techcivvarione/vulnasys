import { useCallback, useEffect, useState } from "react";
import Panel from "../../components/Panel";
import { colors, spacing } from "../../theme/tokens";
import { fetchAssetParameters, createParameter, deleteParameter } from "../../api/assets/parameters";
import { fetchEndpoints } from "../../api/assets/endpoints";
import { LoadingState, ErrorState, EmptyState, primaryButtonStyle, dangerButtonStyle, inputStyle } from "./shared";

const LOCATIONS = ["query", "body", "header", "cookie", "path"];
const EMPTY_FORM = { endpoint_id: "", name: "", location: "query", param_type: "" };

export default function ParametersTab({ asset, isElevated }) {
  const [items, setItems] = useState(null);
  const [error, setError] = useState(false);
  const [endpoints, setEndpoints] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");

  const load = useCallback(() => {
    setError(false);
    fetchAssetParameters(asset.id).then(setItems).catch(() => setError(true));
  }, [asset.id]);

  useEffect(() => { load(); }, [load]);

  useEffect(() => {
    if (!isElevated) return;
    fetchEndpoints(asset.id, { limit: 200 }).then((res) => setEndpoints(res.data)).catch(() => setEndpoints([]));
  }, [asset.id, isElevated]);

  async function handleSubmit(e) {
    e.preventDefault();
    setFormError("");
    if (!form.endpoint_id) {
      setFormError("Select an endpoint first.");
      return;
    }
    try {
      await createParameter(asset.id, form.endpoint_id, {
        name: form.name, location: form.location, param_type: form.param_type || null,
      });
      setForm(EMPTY_FORM);
      setShowForm(false);
      load();
    } catch (err) {
      setFormError(err?.response?.data?.detail || "Unable to save parameter.");
    }
  }

  async function handleDelete(item) {
    if (!window.confirm("Remove this parameter?")) return;
    await deleteParameter(asset.id, item.endpoint_id, item.id);
    load();
  }

  return (
    <Panel title="Parameters">
      <div style={{ color: colors.textMuted, fontSize: 12, marginBottom: spacing.sm }}>
        Every parameter across every endpoint on this asset. To manage an endpoint itself, use the Endpoints tab.
      </div>

      {isElevated && (
        <div style={{ marginBottom: spacing.md }}>
          <button style={primaryButtonStyle} onClick={() => { setForm(EMPTY_FORM); setShowForm((s) => !s); }}>
            {showForm ? "Cancel" : "+ Add Parameter"}
          </button>
        </div>
      )}

      {showForm && (
        <form onSubmit={handleSubmit} style={{ display: "grid", gridTemplateColumns: "2fr 1fr 1fr 1fr auto", gap: spacing.sm, marginBottom: spacing.md }}>
          <select style={inputStyle} value={form.endpoint_id} onChange={(e) => setForm({ ...form, endpoint_id: e.target.value })}>
            <option value="">Select endpoint...</option>
            {endpoints.map((ep) => <option key={ep.id} value={ep.id}>{ep.url}</option>)}
          </select>
          <input style={inputStyle} placeholder="Name" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <select style={inputStyle} value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })}>
            {LOCATIONS.map((l) => <option key={l} value={l}>{l}</option>)}
          </select>
          <input style={inputStyle} placeholder="Type (optional)" value={form.param_type} onChange={(e) => setForm({ ...form, param_type: e.target.value })} />
          <button type="submit" style={primaryButtonStyle}>Add</button>
          {formError && <div style={{ gridColumn: "1 / -1", color: colors.critical, fontSize: 12 }}>{formError}</div>}
        </form>
      )}

      {error && <ErrorState onRetry={load} />}
      {!error && items === null && <LoadingState />}
      {!error && items && items.length === 0 && <EmptyState>No parameters recorded yet.</EmptyState>}
      {!error && items && items.length > 0 && (
        <div className="aw-table-wrap">
          <table className="aw-table">
            <thead>
              <tr>
                <th>Name</th><th>Location</th><th>Type</th><th>Endpoint</th>
                {isElevated && <th></th>}
              </tr>
            </thead>
            <tbody>
              {items.map((p) => (
                <tr key={p.id}>
                  <td>{p.name}</td>
                  <td>{p.location}</td>
                  <td>{p.param_type || "—"}</td>
                  <td style={{ color: colors.textMuted }}>{p.endpoint_url}</td>
                  {isElevated && (
                    <td>
                      <button style={dangerButtonStyle} onClick={() => handleDelete(p)}>Delete</button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Panel>
  );
}
