import { useCallback, useEffect, useRef, useState } from "react";
import Panel from "../../components/Panel";
import { colors, spacing } from "../../theme/tokens";
import { fetchScreenshots, uploadScreenshot, deleteScreenshot, screenshotDownloadUrl } from "../../api/assets/screenshots";
import { LoadingState, ErrorState, EmptyState, primaryButtonStyle, dangerButtonStyle, inputStyle } from "./shared";

export default function ScreenshotsTab({ asset, isElevated }) {
  const [items, setItems] = useState(null);
  const [error, setError] = useState(false);
  const [caption, setCaption] = useState("");
  const [tags, setTags] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const fileRef = useRef(null);

  const load = useCallback(() => {
    setError(false);
    fetchScreenshots(asset.id).then(setItems).catch(() => setError(true));
  }, [asset.id]);

  useEffect(() => { load(); }, [load]);

  async function handleUpload(e) {
    e.preventDefault();
    const file = fileRef.current?.files?.[0];
    if (!file) { setUploadError("Choose an image file first."); return; }
    setUploading(true);
    setUploadError("");
    try {
      await uploadScreenshot(asset.id, {
        file, caption: caption || undefined,
        tags: tags ? tags.split(",").map((t) => t.trim()).filter(Boolean) : undefined,
      });
      setCaption("");
      setTags("");
      if (fileRef.current) fileRef.current.value = "";
      load();
    } catch (err) {
      setUploadError(err?.response?.data?.detail || "Unable to upload screenshot.");
    } finally {
      setUploading(false);
    }
  }

  async function handleDelete(id) {
    if (!window.confirm("Remove this screenshot?")) return;
    await deleteScreenshot(asset.id, id);
    load();
  }

  return (
    <Panel title="Screenshots">
      {isElevated && (
        <form onSubmit={handleUpload} style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr auto", gap: spacing.sm, marginBottom: spacing.md, alignItems: "start" }}>
          <input ref={fileRef} type="file" accept="image/png,image/jpeg,image/gif,image/webp" style={inputStyle} />
          <input style={inputStyle} placeholder="Caption" value={caption} onChange={(e) => setCaption(e.target.value)} />
          <input style={inputStyle} placeholder="Tags (comma-separated)" value={tags} onChange={(e) => setTags(e.target.value)} />
          <button type="submit" style={primaryButtonStyle} disabled={uploading}>{uploading ? "Uploading..." : "Upload"}</button>
          {uploadError && <div style={{ gridColumn: "1 / -1", color: colors.critical, fontSize: 12 }}>{uploadError}</div>}
        </form>
      )}

      {error && <ErrorState onRetry={load} />}
      {!error && items === null && <LoadingState />}
      {!error && items && items.length === 0 && <EmptyState>No screenshots uploaded yet.</EmptyState>}
      {!error && items && items.length > 0 && (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))", gap: spacing.md }}>
          {items.map((s) => (
            <div key={s.id} className="aw-card">
              <a href={screenshotDownloadUrl(asset.id, s.id)} target="_blank" rel="noreferrer">
                <img
                  src={screenshotDownloadUrl(asset.id, s.id)}
                  alt={s.caption || s.original_filename}
                  style={{ width: "100%", height: 140, objectFit: "cover", borderRadius: 6, border: `1px solid ${colors.border}` }}
                />
              </a>
              <div style={{ fontSize: 12, marginTop: spacing.xs }}>{s.caption || s.original_filename}</div>
              <div style={{ fontSize: 11, color: colors.textMuted }}>
                {s.uploaded_by_username || "Unknown"} — {new Date(s.created_at).toLocaleString()}
              </div>
              {s.tags?.length > 0 && (
                <div style={{ fontSize: 11, color: colors.textMuted, marginTop: 2 }}>{s.tags.join(", ")}</div>
              )}
              {isElevated && (
                <button style={{ ...dangerButtonStyle, marginTop: spacing.xs }} onClick={() => handleDelete(s.id)}>Delete</button>
              )}
            </div>
          ))}
        </div>
      )}
    </Panel>
  );
}
