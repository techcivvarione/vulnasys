import { useCallback, useEffect, useState } from "react";
import Panel from "../../components/Panel";
import { colors, spacing } from "../../theme/tokens";
import { fetchEndpoints, createEndpoint, updateEndpoint, deleteEndpoint } from "../../api/assets/endpoints";
import { LoadingState, ErrorState, EmptyState, Pill, primaryButtonStyle, ghostButtonStyle, dangerButtonStyle, inputStyle } from "./shared";

const METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"];
const STATUSES = ["Active", "Deprecated", "Untested"];
const PAGE_SIZE = 25;
const EMPTY_FORM = { url: "", method: "GET", auth_required: false, status: "Untested", notes: "" };

const STATUS_TONE = { Active: "low", Deprecated: "critical", Untested: "muted" };

export default function EndpointsTab({ asset, isElevated }) {
  const [items, setItems] = useState(null);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState(false);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(0);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editingId, setEditingId] = useState(null);
  const [formError, setFormError] = useState("");

  const load = useCallback(() => {
    setError(false);
    fetchEndpoints(asset.id, {
      search: search || undefined,
      status: statusFilter || undefined,
      limit: PAGE_SIZE,
      offset: page * PAGE_SIZE,
    })
      .then((res) => { setItems(res.data); setTotal(res.total); })
      .catch(() => setError(true));
  }, [asset.id, search, statusFilter, page]);

  useEffect(() => { load(); }, [load]);

  async function handleSubmit(e) {
    e.preventDefault();
    setFormError("");
    try {
      if (editingId) await updateEndpoint(asset.id, editingId, form);
      else await createEndpoint(asset.id, form);
      setForm(EMPTY_FORM);
      setEditingId(null);
      setShowForm(false);
      load();
    } catch (err) {
      setFormError(err?.response?.data?.detail || "Unable to save endpoint.");
    }
  }

  function startEdit(item) {
    setForm({ url: item.url, method: item.method, auth_required: item.auth_required, status: item.status, notes: item.notes || "" });
    setEditingId(item.id);
    setShowForm(true);
  }

  async function handleDelete(id) {
    if (!window.confirm("Remove this endpoint?")) return;
    await deleteEndpoint(asset.id, id);
    load();
  }

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <Panel title="Endpoints">
      <div style={{ display: "flex", justifyContent: "space-between", gap: spacing.sm, marginBottom: spacing.md, flexWrap: "wrap" }}>
        <div style={{ display: "flex", gap: spacing.sm, flexWrap: "wrap" }}>
          <input
            style={inputStyle}
            placeholder="Search URL or notes..."
            value={search}
            onChange={(e) => { setPage(0); setSearch(e.target.value); }}
          />
          <select style={inputStyle} value={statusFilter} onChange={(e) => { setPage(0); setStatusFilter(e.target.value); }}>
            <option value="">All Statuses</option>
            {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
        {isElevated && (
          <button style={primaryButtonStyle} onClick={() => { setForm(EMPTY_FORM); setEditingId(null); setShowForm((s) => !s); }}>
            {showForm ? "Cancel" : "+ Add Endpoint"}
          </button>
        )}
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} style={{ display: "grid", gridTemplateColumns: "2fr 1fr 1fr auto", gap: spacing.sm, marginBottom: spacing.md, alignItems: "start" }}>
          <input style={inputStyle} placeholder="/api/path" required value={form.url} onChange={(e) => setForm({ ...form, url: e.target.value })} />
          <select style={inputStyle} value={form.method} onChange={(e) => setForm({ ...form, method: e.target.value })}>
            {METHODS.map((m) => <option key={m} value={m}>{m}</option>)}
          </select>
          <select style={inputStyle} value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
            {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <button type="submit" style={primaryButtonStyle}>{editingId ? "Save" : "Add"}</button>
          <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12, color: colors.textMuted }}>
            <input type="checkbox" checked={form.auth_required} onChange={(e) => setForm({ ...form, auth_required: e.target.checked })} />
            Authentication Required
          </label>
          <input style={{ ...inputStyle, gridColumn: "2 / span 3" }} placeholder="Notes" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
          {formError && <div style={{ gridColumn: "1 / -1", color: colors.critical, fontSize: 12 }}>{formError}</div>}
        </form>
      )}

      {error && <ErrorState onRetry={load} />}
      {!error && items === null && <LoadingState />}
      {!error && items && items.length === 0 && <EmptyState>No endpoints recorded yet.</EmptyState>}
      {!error && items && items.length > 0 && (
        <>
          <div className="aw-table-wrap">
            <table className="aw-table">
              <thead>
                <tr>
                  <th>URL</th><th>Method</th><th>Auth</th><th>Params</th><th>Status</th>
                  {isElevated && <th></th>}
                </tr>
              </thead>
              <tbody>
                {items.map((e) => (
                  <tr key={e.id}>
                    <td>{e.url}</td>
                    <td>{e.method}</td>
                    <td>{e.auth_required ? "Yes" : "No"}</td>
                    <td>{e.parameters_count}</td>
                    <td><Pill tone={STATUS_TONE[e.status] || "muted"}>{e.status}</Pill></td>
                    {isElevated && (
                      <td>
                        <div style={{ display: "flex", gap: spacing.xs }}>
                          <button style={ghostButtonStyle} onClick={() => startEdit(e)}>Edit</button>
                          <button style={dangerButtonStyle} onClick={() => handleDelete(e.id)}>Delete</button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: spacing.md, fontSize: 12, color: colors.textMuted }}>
            <span>{total} total</span>
            <div style={{ display: "flex", gap: spacing.sm }}>
              <button style={ghostButtonStyle} disabled={page === 0} onClick={() => setPage((p) => p - 1)}>Previous</button>
              <span>Page {page + 1} of {totalPages}</span>
              <button style={ghostButtonStyle} disabled={page + 1 >= totalPages} onClick={() => setPage((p) => p + 1)}>Next</button>
            </div>
          </div>
        </>
      )}
    </Panel>
  );
}
