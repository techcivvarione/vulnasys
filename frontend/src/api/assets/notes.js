import api from "../client";

export async function fetchNotes(assetId) {
  const res = await api.get(`/assets/${assetId}/notes/`);
  return res.data;
}

export async function createNote(assetId, payload) {
  const res = await api.post(`/assets/${assetId}/notes/`, payload);
  return res.data;
}

export async function updateNote(assetId, noteId, payload) {
  const res = await api.patch(`/assets/${assetId}/notes/${noteId}`, payload);
  return res.data;
}

export async function deleteNote(assetId, noteId) {
  await api.delete(`/assets/${assetId}/notes/${noteId}`);
}
