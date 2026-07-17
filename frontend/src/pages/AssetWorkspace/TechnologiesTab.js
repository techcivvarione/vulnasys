import { useCallback, useEffect, useState } from "react";
import Panel from "../../components/Panel";
import { colors, spacing } from "../../theme/tokens";
import { fetchTechnologies, createTechnology, updateTechnology, deleteTechnology } from "../../api/assets/technologies";
import { LoadingState, ErrorState, EmptyState, primaryButtonStyle, ghostButtonStyle, dangerButtonStyle, inputStyle } from "./shared";

const EMPTY_FORM = { name: "", version: "", vendor: "", notes: "" };

export default function TechnologiesTab({ asset, isElevated }) {
  const [items, setItems] = useState(null);
  const [error, setError] = useState(false);
  const [search, setSearch] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editingId, setEditingId] = useState(null);
  const [formError, setFormError] = useState("");

  const load = useCallback(() => {
    setError(false);
    fetchTechnologies(asset.id, search ? { search } : {})
      .then(setItems)
      .catch(() => setError(true));
  }, [asset.id, search]);

  useEffect(() => { load(); }, [load]);

  async function handleSubmit(e) {
    e.preventDefault();
    setFormError("");
    try {
      if (editingId) {
        await updateTechnology(asset.id, editingId, form);
      } else {
        await createTechnology(asset.id, form);
      }
      setForm(EMPTY_FORM);
      setEditingId(null);
      setShowForm(false);
      load();
    } catch (err) {
      setFormError(err?.response?.data?.detail || "Unable to save technology.");
    }
  }

  function startEdit(item) {
    setForm({ name: item.name, version: item.version || "", vendor: item.vendor || "", notes: item.notes || "" });
    setEditingId(item.id);
    setShowForm(true);
  }

  async function handleDelete(id) {
    if (!window.confirm("Remove this technology?")) return;
    await deleteTechnology(asset.id, id);
    load();
  }

  return (
    <Panel title="Technologies">
      <div style={{ display: "flex", justifyContent: "space-between", gap: spacing.sm, marginBottom: spacing.md, flexWrap: "wrap" }}>
        <input
          style={inputStyle}
          placeholder="Search technologies..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        {isElevated && (
          <button
            style={primaryButtonStyle}
            onClick={() => { setForm(EMPTY_FORM); setEditingId(null); setShowForm((s) => !s); }}
          >
            {showForm ? "Cancel" : "+ Add Technology"}
          </button>
        )}
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr auto", gap: spacing.sm, marginBottom: spacing.md, alignItems: "start" }}>
          <input style={inputStyle} placeholder="Name" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <input style={inputStyle} placeholder="Version" value={form.version} onChange={(e) => setForm({ ...form, version: e.target.value })} />
          <input style={inputStyle} placeholder="Vendor" value={form.vendor} onChange={(e) => setForm({ ...form, vendor: e.target.value })} />
          <button type="submit" style={primaryButtonStyle}>{editingId ? "Save" : "Add"}</button>
          {formError && <div style={{ gridColumn: "1 / -1", color: colors.critical, fontSize: 12 }}>{formError}</div>}
        </form>
      )}

      {error && <ErrorState onRetry={load} />}
      {!error && items === null && <LoadingState />}
      {!error && items && items.length === 0 && <EmptyState>No technologies recorded yet.</EmptyState>}
      {!error && items && items.length > 0 && (
        <div className="aw-table-wrap">
          <table className="aw-table">
            <thead>
              <tr>
                <th>Name</th><th>Version</th><th>Vendor</th><th>Notes</th>
                {isElevated && <th></th>}
              </tr>
            </thead>
            <tbody>
              {items.map((t) => (
                <tr key={t.id}>
                  <td>{t.name}</td>
                  <td>{t.version || "—"}</td>
                  <td>{t.vendor || "—"}</td>
                  <td style={{ color: colors.textMuted }}>{t.notes || "—"}</td>
                  {isElevated && (
                    <td>
                      <div style={{ display: "flex", gap: spacing.xs }}>
                        <button style={ghostButtonStyle} onClick={() => startEdit(t)}>Edit</button>
                        <button style={dangerButtonStyle} onClick={() => handleDelete(t.id)}>Delete</button>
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
