import { useCallback, useEffect, useRef, useState } from "react";
import Panel from "../../components/Panel";
import { colors, spacing } from "../../theme/tokens";
import { fetchEvidence, createTextEvidence, uploadFileEvidence, deleteEvidence, evidenceDownloadUrl } from "../../api/assets/evidence";
import { LoadingState, ErrorState, EmptyState, Pill, primaryButtonStyle, dangerButtonStyle, inputStyle } from "./shared";

const TEXT_TYPES = ["http_request", "http_response", "burp_request", "burp_response", "nmap_output", "command_output", "log"];
const FILE_TYPES = ["file", "image"];
const ALL_TYPES = [...TEXT_TYPES, ...FILE_TYPES];

const EMPTY_FORM = { evidence_type: "nmap_output", title: "", description: "", content: "", tags: "" };

export default function EvidenceTab({ asset, isElevated }) {
  const [items, setItems] = useState(null);
  const [error, setError] = useState(false);
  const [typeFilter, setTypeFilter] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);
  const fileRef = useRef(null);

  const isFileType = FILE_TYPES.includes(form.evidence_type);

  const load = useCallback(() => {
    setError(false);
    fetchEvidence(asset.id, typeFilter ? { evidence_type: typeFilter } : {}).then(setItems).catch(() => setError(true));
  }, [asset.id, typeFilter]);

  useEffect(() => { load(); }, [load]);

  async function handleSubmit(e) {
    e.preventDefault();
    setFormError("");
    setSaving(true);
    const tags = form.tags ? form.tags.split(",").map((t) => t.trim()).filter(Boolean) : undefined;
    try {
      if (isFileType) {
        const file = fileRef.current?.files?.[0];
        if (!file) throw new Error("Choose a file first.");
        await uploadFileEvidence(asset.id, {
          evidenceType: form.evidence_type, title: form.title, description: form.description || undefined, tags, file,
        });
        if (fileRef.current) fileRef.current.value = "";
      } else {
        await createTextEvidence(asset.id, {
          evidence_type: form.evidence_type, title: form.title, description: form.description || null,
          content: form.content, tags: tags || null,
        });
      }
      setForm(EMPTY_FORM);
      setShowForm(false);
      load();
    } catch (err) {
      setFormError(err?.response?.data?.detail || err.message || "Unable to save evidence.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(id) {
    if (!window.confirm("Remove this evidence item?")) return;
    await deleteEvidence(asset.id, id);
    load();
  }

  return (
    <Panel title="Evidence">
      <div style={{ color: colors.textMuted, fontSize: 12, marginBottom: spacing.sm }}>
        Evidence storage only — not Findings. HTTP/Burp requests &amp; responses, Nmap output, command output,
        logs, files, and images.
      </div>

      <div style={{ display: "flex", justifyContent: "space-between", gap: spacing.sm, marginBottom: spacing.md, flexWrap: "wrap" }}>
        <select style={inputStyle} value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
          <option value="">All Types</option>
          {ALL_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
        {isElevated && (
          <button style={primaryButtonStyle} onClick={() => { setForm(EMPTY_FORM); setShowForm((s) => !s); }}>
            {showForm ? "Cancel" : "+ Add Evidence"}
          </button>
        )}
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} style={{ display: "grid", gap: spacing.sm, marginBottom: spacing.md }}>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 2fr", gap: spacing.sm }}>
            <select style={inputStyle} value={form.evidence_type} onChange={(e) => setForm({ ...form, evidence_type: e.target.value })}>
              {ALL_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
            <input style={inputStyle} placeholder="Title" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          </div>
          <input style={inputStyle} placeholder="Description (optional)" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          <input style={inputStyle} placeholder="Tags (comma-separated)" value={form.tags} onChange={(e) => setForm({ ...form, tags: e.target.value })} />
          {isFileType ? (
            <input ref={fileRef} type="file" style={inputStyle} />
          ) : (
            <textarea
              style={{ ...inputStyle, minHeight: 120, fontFamily: "monospace" }}
              placeholder="Paste content here..."
              required
              value={form.content}
              onChange={(e) => setForm({ ...form, content: e.target.value })}
            />
          )}
          <div>
            <button type="submit" style={primaryButtonStyle} disabled={saving}>{saving ? "Saving..." : "Save"}</button>
          </div>
          {formError && <div style={{ color: colors.critical, fontSize: 12 }}>{formError}</div>}
        </form>
      )}

      {error && <ErrorState onRetry={load} />}
      {!error && items === null && <LoadingState />}
      {!error && items && items.length === 0 && <EmptyState>No evidence recorded yet.</EmptyState>}
      {!error && items && items.length > 0 && (
        <div style={{ display: "grid", gap: spacing.sm }}>
          {items.map((ev) => (
            <div key={ev.id} className="aw-card">
              <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: spacing.sm }}>
                <div>
                  <strong>{ev.title}</strong> <Pill tone="info">{ev.evidence_type}</Pill>
                </div>
                <span style={{ fontSize: 11, color: colors.textMuted }}>
                  {ev.created_by_username || "Unknown"} — {new Date(ev.created_at).toLocaleString()}
                </span>
              </div>
              {ev.description && <div style={{ fontSize: 12, color: colors.textMuted, marginTop: spacing.xs }}>{ev.description}</div>}
              {ev.has_file ? (
                <a href={evidenceDownloadUrl(asset.id, ev.id)} target="_blank" rel="noreferrer" style={{ color: colors.gold, fontSize: 12 }}>
                  Download {ev.original_filename}
                </a>
              ) : (
                <pre style={{ fontSize: 12, whiteSpace: "pre-wrap", background: "rgba(0,0,0,0.3)", padding: spacing.sm, borderRadius: 6, marginTop: spacing.xs }}>
                  {ev.content}
                </pre>
              )}
              {isElevated && (
                <button style={{ ...dangerButtonStyle, marginTop: spacing.xs }} onClick={() => handleDelete(ev.id)}>Delete</button>
              )}
            </div>
          ))}
        </div>
      )}
    </Panel>
  );
}
