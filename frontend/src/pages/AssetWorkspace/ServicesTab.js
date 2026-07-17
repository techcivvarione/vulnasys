import { useCallback, useEffect, useState } from "react";
import Panel from "../../components/Panel";
import { colors, spacing } from "../../theme/tokens";
import { fetchServices, createService, updateService, deleteService } from "../../api/assets/services";
import { LoadingState, ErrorState, EmptyState, Pill, primaryButtonStyle, ghostButtonStyle, dangerButtonStyle, inputStyle } from "./shared";

const SERVICE_TYPES = ["HTTP", "HTTPS", "SSH", "FTP", "SMTP", "DNS", "Database", "Custom"];
const STATES = ["open", "closed", "filtered"];
const EMPTY_FORM = { service_type: "HTTP", port: "", protocol: "", state: "open", banner: "", version: "", notes: "" };

const STATE_TONE = { open: "critical", filtered: "medium", closed: "muted" };

export default function ServicesTab({ asset, isElevated }) {
  const [items, setItems] = useState(null);
  const [error, setError] = useState(false);
  const [stateFilter, setStateFilter] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editingId, setEditingId] = useState(null);
  const [formError, setFormError] = useState("");

  const load = useCallback(() => {
    setError(false);
    fetchServices(asset.id, stateFilter ? { state: stateFilter } : {})
      .then(setItems)
      .catch(() => setError(true));
  }, [asset.id, stateFilter]);

  useEffect(() => { load(); }, [load]);

  async function handleSubmit(e) {
    e.preventDefault();
    setFormError("");
    try {
      const payload = { ...form, port: form.port ? Number(form.port) : null };
      if (editingId) await updateService(asset.id, editingId, payload);
      else await createService(asset.id, payload);
      setForm(EMPTY_FORM);
      setEditingId(null);
      setShowForm(false);
      load();
    } catch (err) {
      setFormError(err?.response?.data?.detail || "Unable to save service.");
    }
  }

  function startEdit(item) {
    setForm({
      service_type: item.service_type, port: item.port || "", protocol: item.protocol || "",
      state: item.state, banner: item.banner || "", version: item.version || "", notes: item.notes || "",
    });
    setEditingId(item.id);
    setShowForm(true);
  }

  async function handleDelete(id) {
    if (!window.confirm("Remove this service?")) return;
    await deleteService(asset.id, id);
    load();
  }

  return (
    <Panel title="Services">
      <div style={{ display: "flex", justifyContent: "space-between", gap: spacing.sm, marginBottom: spacing.md, flexWrap: "wrap" }}>
        <select style={inputStyle} value={stateFilter} onChange={(e) => setStateFilter(e.target.value)}>
          <option value="">All States</option>
          {STATES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
        {isElevated && (
          <button style={primaryButtonStyle} onClick={() => { setForm(EMPTY_FORM); setEditingId(null); setShowForm((s) => !s); }}>
            {showForm ? "Cancel" : "+ Add Service"}
          </button>
        )}
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: spacing.sm, marginBottom: spacing.md }}>
          <select style={inputStyle} value={form.service_type} onChange={(e) => setForm({ ...form, service_type: e.target.value })}>
            {SERVICE_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <input style={inputStyle} placeholder="Port" type="number" value={form.port} onChange={(e) => setForm({ ...form, port: e.target.value })} />
          <select style={inputStyle} value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })}>
            {STATES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <input style={inputStyle} placeholder="Protocol" value={form.protocol} onChange={(e) => setForm({ ...form, protocol: e.target.value })} />
          <input style={inputStyle} placeholder="Banner" value={form.banner} onChange={(e) => setForm({ ...form, banner: e.target.value })} />
          <input style={inputStyle} placeholder="Version" value={form.version} onChange={(e) => setForm({ ...form, version: e.target.value })} />
          <input style={{ ...inputStyle, gridColumn: "1 / -1" }} placeholder="Notes" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
          <button type="submit" style={primaryButtonStyle}>{editingId ? "Save" : "Add"}</button>
          {formError && <div style={{ gridColumn: "1 / -1", color: colors.critical, fontSize: 12 }}>{formError}</div>}
        </form>
      )}

      {error && <ErrorState onRetry={load} />}
      {!error && items === null && <LoadingState />}
      {!error && items && items.length === 0 && <EmptyState>No services recorded yet.</EmptyState>}
      {!error && items && items.length > 0 && (
        <div className="aw-table-wrap">
          <table className="aw-table">
            <thead>
              <tr>
                <th>Type</th><th>Port</th><th>Protocol</th><th>State</th><th>Banner</th><th>Version</th>
                {isElevated && <th></th>}
              </tr>
            </thead>
            <tbody>
              {items.map((s) => (
                <tr key={s.id}>
                  <td>{s.service_type}</td>
                  <td>{s.port ?? "—"}</td>
                  <td>{s.protocol || "—"}</td>
                  <td><Pill tone={STATE_TONE[s.state] || "muted"}>{s.state}</Pill></td>
                  <td style={{ color: colors.textMuted }}>{s.banner || "—"}</td>
                  <td>{s.version || "—"}</td>
                  {isElevated && (
                    <td>
                      <div style={{ display: "flex", gap: spacing.xs }}>
                        <button style={ghostButtonStyle} onClick={() => startEdit(s)}>Edit</button>
                        <button style={dangerButtonStyle} onClick={() => handleDelete(s.id)}>Delete</button>
                      </div>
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
