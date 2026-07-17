import api from "../client";

export async function fetchScreenshots(assetId) {
  const res = await api.get(`/assets/${assetId}/screenshots/`);
  return res.data;
}

export async function uploadScreenshot(assetId, { file, caption, tags }) {
  const form = new FormData();
  form.append("file", file);
  if (caption) form.append("caption", caption);
  if (tags && tags.length) form.append("tags", JSON.stringify(tags));

  const res = await api.post(`/assets/${assetId}/screenshots/`, form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}

export async function updateScreenshot(assetId, screenshotId, payload) {
  const res = await api.patch(`/assets/${assetId}/screenshots/${screenshotId}`, payload);
  return res.data;
}

export async function deleteScreenshot(assetId, screenshotId) {
  await api.delete(`/assets/${assetId}/screenshots/${screenshotId}`);
}

const API_BASE = process.env.REACT_APP_API_URL || "http://localhost:8000";

/* Downloads are never a public static URL -- this is a plain authenticated
   GET, so the browser's normal same-site cookie handling covers it (no
   XHR/axios round-trip needed), same RBAC as every other read. */
export function screenshotDownloadUrl(assetId, screenshotId) {
  return `${API_BASE}/assets/${assetId}/screenshots/${screenshotId}/download`;
}
