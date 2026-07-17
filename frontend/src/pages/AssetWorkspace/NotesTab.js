import { useCallback, useEffect, useState } from "react";
import Panel from "../../components/Panel";
import { colors, spacing } from "../../theme/tokens";
import { fetchNotes, createNote, updateNote, deleteNote } from "../../api/assets/notes";
import { LoadingState, ErrorState, EmptyState, primaryButtonStyle, ghostButtonStyle, dangerButtonStyle, inputStyle } from "./shared";

export default function NotesTab({ asset, isElevated, currentUser }) {
  const [items, setItems] = useState(null);
  const [error, setError] = useState(false);
  const [body, setBody] = useState("");
  const [tags, setTags] = useState("");
  const [formError, setFormError] = useState("");
  const [editingId, setEditingId] = useState(null);
  const [editBody, setEditBody] = useState("");

  const load = useCallback(() => {
    setError(false);
    fetchNotes(asset.id).then(setItems).catch(() => setError(true));
  }, [asset.id]);

  useEffect(() => { load(); }, [load]);

  async function handleCreate(e) {
    e.preventDefault();
    setFormError("");
    try {
      await createNote(asset.id, {
        body, tags: tags ? tags.split(",").map((t) => t.trim()).filter(Boolean) : null,
      });
      setBody("");
      setTags("");
      load();
    } catch (err) {
      setFormError(err?.response?.data?.detail || "Unable to save note.");
    }
  }

  function canModify(note) {
    return isElevated || note.created_by === currentUser?.id;
  }

  async function handleSaveEdit(note) {
    try {
      await updateNote(asset.id, note.id, { body: editBody, tags: note.tags });
      setEditingId(null);
      load();
    } catch (err) {
      setFormError(err?.response?.data?.detail || "Unable to save changes.");
    }
  }

  async function handleDelete(id) {
    if (!window.confirm("Remove this note?")) return;
    await deleteNote(asset.id, id);
    load();
  }

  return (
    <Panel title="Notes">
      <div style={{ color: colors.textMuted, fontSize: 12, marginBottom: spacing.sm }}>
        Use @username to mention a teammate. Edit history is recorded in the Timeline tab.
      </div>

      <form onSubmit={handleCreate} style={{ display: "grid", gap: spacing.sm, marginBottom: spacing.md }}>
        <textarea
          style={{ ...inputStyle, minHeight: 80 }}
          placeholder="Write a note... (@username to mention)"
          required
          value={body}
          onChange={(e) => setBody(e.target.value)}
        />
        <input style={inputStyle} placeholder="Tags (comma-separated)" value={tags} onChange={(e) => setTags(e.target.value)} />
        <div>
          <button type="submit" style={primaryButtonStyle}>Add Note</button>
        </div>
        {formError && <div style={{ color: colors.critical, fontSize: 12 }}>{formError}</div>}
      </form>

      {error && <ErrorState onRetry={load} />}
      {!error && items === null && <LoadingState />}
      {!error && items && items.length === 0 && <EmptyState>No notes recorded yet.</EmptyState>}
      {!error && items && items.length > 0 && (
        <div style={{ display: "grid", gap: spacing.sm }}>
          {items.map((n) => (
            <div key={n.id} className="aw-card">
              <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: spacing.sm }}>
                <span style={{ fontSize: 12, color: colors.text }}>{n.created_by_username || "Unknown"}</span>
                <span style={{ fontSize: 11, color: colors.textMuted }}>
                  {new Date(n.created_at).toLocaleString()}
                  {n.updated_at !== n.created_at && " (edited)"}
                </span>
              </div>

              {editingId === n.id ? (
                <div style={{ display: "grid", gap: spacing.xs, marginTop: spacing.xs }}>
                  <textarea style={{ ...inputStyle, minHeight: 60 }} value={editBody} onChange={(e) => setEditBody(e.target.value)} />
                  <div style={{ display: "flex", gap: spacing.xs }}>
                    <button style={primaryButtonStyle} onClick={() => handleSaveEdit(n)}>Save</button>
                    <button style={ghostButtonStyle} onClick={() => setEditingId(null)}>Cancel</button>
                  </div>
                </div>
              ) : (
                <div style={{ fontSize: 13, whiteSpace: "pre-wrap", marginTop: spacing.xs }}>{n.body}</div>
              )}

              {n.mentioned_usernames?.length > 0 && (
                <div style={{ fontSize: 11, color: colors.textMuted, marginTop: spacing.xs }}>
                  Mentions: {n.mentioned_usernames.join(", ")}
                </div>
              )}
              {n.tags?.length > 0 && (
                <div style={{ fontSize: 11, color: colors.textMuted, marginTop: 2 }}>{n.tags.join(", ")}</div>
              )}

              {editingId !== n.id && canModify(n) && (
                <div style={{ display: "flex", gap: spacing.xs, marginTop: spacing.sm }}>
                  <button style={ghostButtonStyle} onClick={() => { setEditingId(n.id); setEditBody(n.body); }}>Edit</button>
                  <button style={dangerButtonStyle} onClick={() => handleDelete(n.id)}>Delete</button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </Panel>
  );
}
