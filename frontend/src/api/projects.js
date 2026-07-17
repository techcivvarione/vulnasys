import api from "./client";

/* ---------------- Project CRUD ---------------- */

export async function fetchProjects(params = {}) {
  const res = await api.get("/projects/", { params });
  return {
    data: res.data,
    total: Number(res.headers["x-total-count"] ?? res.data.length),
  };
}

export async function fetchProject(id) {
  const res = await api.get(`/projects/${id}`);
  return res.data;
}

export async function createProject(payload) {
  const res = await api.post("/projects/", payload);
  return res.data;
}

export async function updateProject(id, payload) {
  const res = await api.patch(`/projects/${id}`, payload);
  return res.data;
}

export async function archiveProject(id) {
  const res = await api.post(`/projects/${id}/archive`);
  return res.data;
}

export async function restoreProject(id) {
  const res = await api.post(`/projects/${id}/restore`);
  return res.data;
}

/* ---------------- Scope & Rules of Engagement ---------------- */

export async function fetchScope(id) {
  const res = await api.get(`/projects/${id}/scope`);
  return res.data;
}

export async function updateScope(id, payload) {
  const res = await api.patch(`/projects/${id}/scope`, payload);
  return res.data;
}

export async function lockScope(id) {
  const res = await api.post(`/projects/${id}/scope/lock`);
  return res.data;
}

export async function unlockScope(id) {
  const res = await api.post(`/projects/${id}/scope/unlock`);
  return res.data;
}

export async function addScopeException(id, description) {
  const res = await api.post(`/projects/${id}/scope/exceptions`, { description });
  return res.data;
}

export async function removeScopeException(id, exceptionId) {
  await api.delete(`/projects/${id}/scope/exceptions/${exceptionId}`);
}

/* ---------------- Team & Assignments ---------------- */

export async function fetchTeam(id) {
  const res = await api.get(`/projects/${id}/team`);
  return res.data;
}

export async function addTeamMember(id, payload) {
  const res = await api.post(`/projects/${id}/team`, payload);
  return res.data;
}

export async function updateTeamMember(id, memberId, roleOnProject) {
  const res = await api.patch(`/projects/${id}/team/${memberId}`, { role_on_project: roleOnProject });
  return res.data;
}

export async function removeTeamMember(id, memberId) {
  await api.delete(`/projects/${id}/team/${memberId}`);
}

/* ---------------- Milestones / Timeline ---------------- */

export async function fetchMilestones(id) {
  const res = await api.get(`/projects/${id}/milestones`);
  return res.data;
}

export async function createMilestone(id, payload) {
  const res = await api.post(`/projects/${id}/milestones`, payload);
  return res.data;
}

export async function updateMilestone(id, milestoneId, payload) {
  const res = await api.patch(`/projects/${id}/milestones/${milestoneId}`, payload);
  return res.data;
}

export async function deleteMilestone(id, milestoneId) {
  await api.delete(`/projects/${id}/milestones/${milestoneId}`);
}

/* ---------------- Methodology Checklist ---------------- */

export async function fetchChecklist(id) {
  const res = await api.get(`/projects/${id}/checklist`);
  return res.data;
}

export async function fetchChecklistCoverage(id) {
  const res = await api.get(`/projects/${id}/checklist/coverage`);
  return res.data;
}

export async function createChecklistItem(id, payload) {
  const res = await api.post(`/projects/${id}/checklist`, payload);
  return res.data;
}

export async function updateChecklistItem(id, itemId, payload) {
  const res = await api.patch(`/projects/${id}/checklist/${itemId}`, payload);
  return res.data;
}

export async function deleteChecklistItem(id, itemId) {
  await api.delete(`/projects/${id}/checklist/${itemId}`);
}

/* ---------------- Comments / Collaboration ---------------- */

export async function fetchComments(id) {
  const res = await api.get(`/projects/${id}/comments`);
  return res.data;
}

export async function createComment(id, payload) {
  const res = await api.post(`/projects/${id}/comments`, payload);
  return res.data;
}

export async function updateComment(id, commentId, body) {
  const res = await api.patch(`/projects/${id}/comments/${commentId}`, { body });
  return res.data;
}

export async function resolveComment(id, commentId) {
  const res = await api.post(`/projects/${id}/comments/${commentId}/resolve`);
  return res.data;
}

export async function unresolveComment(id, commentId) {
  const res = await api.post(`/projects/${id}/comments/${commentId}/unresolve`);
  return res.data;
}

export async function deleteComment(id, commentId) {
  await api.delete(`/projects/${id}/comments/${commentId}`);
}

/* ---------------- Closure / Archival ---------------- */

export async function fetchClosureReadiness(id) {
  const res = await api.get(`/projects/${id}/closure/readiness`);
  return res.data;
}

export async function fetchClosureSummary(id) {
  const res = await api.get(`/projects/${id}/closure/summary`);
  return res.data;
}

export async function closeProject(id) {
  const res = await api.post(`/projects/${id}/close`);
  return res.data;
}

export async function reopenProject(id) {
  const res = await api.post(`/projects/${id}/reopen`);
  return res.data;
}

export async function recordSignoff(id, note) {
  const res = await api.post(`/projects/${id}/signoff`, { note: note || null });
  return res.data;
}
