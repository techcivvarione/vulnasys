import api from "../client";

const API_BASE = process.env.REACT_APP_API_URL || "http://localhost:8000";

export async function fetchEvidence(assetId, params = {}) {
  const res = await api.get(`/assets/${assetId}/evidence/`, { params });
  return res.data;
}

/* Text-based types (http_request, http_response, burp_request,
   burp_response, nmap_output, command_output, log). */
export async function createTextEvidence(assetId, payload) {
  const res = await api.post(`/assets/${assetId}/evidence/`, payload);
  return res.data;
}

/* File-based types (file, image) -- multipart upload. */
export async function uploadFileEvidence(assetId, { evidenceType, title, description, tags, file }) {
  const form = new FormData();
  form.append("evidence_type", evidenceType);
  form.append("title", title);
  if (description) form.append("description", description);
  if (tags && tags.length) form.append("tags", JSON.stringify(tags));
  form.append("file", file);

  const res = await api.post(`/assets/${assetId}/evidence/upload`, form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}

export async function updateEvidence(assetId, evidenceId, payload) {
  const res = await api.patch(`/assets/${assetId}/evidence/${evidenceId}`, payload);
  return res.data;
}

export async function deleteEvidence(assetId, evidenceId) {
  await api.delete(`/assets/${assetId}/evidence/${evidenceId}`);
}

export function evidenceDownloadUrl(assetId, evidenceId) {
  return `${API_BASE}/assets/${assetId}/evidence/${evidenceId}/download`;
}
