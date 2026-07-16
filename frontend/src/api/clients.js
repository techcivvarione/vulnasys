import api from "./client";

export async function fetchClients(params = {}) {
  const res = await api.get("/clients/", { params });
  return {
    data: res.data,
    total: Number(res.headers["x-total-count"] ?? res.data.length),
  };
}

export async function fetchClientStats() {
  const res = await api.get("/clients/stats");
  return res.data;
}

export async function fetchClient(id) {
  const res = await api.get(`/clients/${id}`);
  return res.data;
}

export async function createClient(payload) {
  const res = await api.post("/clients/", payload);
  return res.data;
}

export async function updateClient(id, payload) {
  const res = await api.patch(`/clients/${id}`, payload);
  return res.data;
}

export async function archiveClient(id) {
  const res = await api.post(`/clients/${id}/archive`);
  return res.data;
}

export async function restoreClient(id) {
  const res = await api.post(`/clients/${id}/restore`);
  return res.data;
}

/* ---------------- Contacts ---------------- */

export async function fetchContacts(clientId) {
  const res = await api.get(`/clients/${clientId}/contacts`);
  return res.data;
}

export async function createContact(clientId, payload) {
  const res = await api.post(`/clients/${clientId}/contacts`, payload);
  return res.data;
}

export async function updateContact(clientId, contactId, payload) {
  const res = await api.patch(`/clients/${clientId}/contacts/${contactId}`, payload);
  return res.data;
}

export async function deleteContact(clientId, contactId) {
  await api.delete(`/clients/${clientId}/contacts/${contactId}`);
}

/* ---------------- Notes ---------------- */

export async function fetchNotes(clientId) {
  const res = await api.get(`/clients/${clientId}/notes`);
  return res.data;
}

export async function createNote(clientId, body) {
  const res = await api.post(`/clients/${clientId}/notes`, { body });
  return res.data;
}

export async function updateNote(clientId, noteId, body) {
  const res = await api.patch(`/clients/${clientId}/notes/${noteId}`, { body });
  return res.data;
}

export async function deleteNote(clientId, noteId) {
  await api.delete(`/clients/${clientId}/notes/${noteId}`);
}

/* ---------------- Tags ---------------- */

export async function fetchTags(clientId) {
  const res = await api.get(`/clients/${clientId}/tags`);
  return res.data;
}

export async function addTag(clientId, tag) {
  const res = await api.post(`/clients/${clientId}/tags`, { tag });
  return res.data;
}

export async function removeTag(clientId, tagId) {
  await api.delete(`/clients/${clientId}/tags/${tagId}`);
}

/* ---------------- Activity timeline ---------------- */

export async function fetchActivity(clientId, params = {}) {
  const res = await api.get(`/clients/${clientId}/activity`, { params });
  return res.data;
}

/* ---------------- Linked projects (read-only) ---------------- */

export async function fetchLinkedProjects(clientId) {
  const res = await api.get(`/clients/${clientId}/projects`);
  return res.data;
}
