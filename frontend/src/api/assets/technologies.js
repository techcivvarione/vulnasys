import api from "../client";

export async function fetchTechnologies(assetId, params = {}) {
  const res = await api.get(`/assets/${assetId}/technologies/`, { params });
  return res.data;
}

export async function createTechnology(assetId, payload) {
  const res = await api.post(`/assets/${assetId}/technologies/`, payload);
  return res.data;
}

export async function updateTechnology(assetId, technologyId, payload) {
  const res = await api.patch(`/assets/${assetId}/technologies/${technologyId}`, payload);
  return res.data;
}

export async function deleteTechnology(assetId, technologyId) {
  await api.delete(`/assets/${assetId}/technologies/${technologyId}`);
}
