import api from "../client";

export async function fetchServices(assetId, params = {}) {
  const res = await api.get(`/assets/${assetId}/services/`, { params });
  return res.data;
}

export async function createService(assetId, payload) {
  const res = await api.post(`/assets/${assetId}/services/`, payload);
  return res.data;
}

export async function updateService(assetId, serviceId, payload) {
  const res = await api.patch(`/assets/${assetId}/services/${serviceId}`, payload);
  return res.data;
}

export async function deleteService(assetId, serviceId) {
  await api.delete(`/assets/${assetId}/services/${serviceId}`);
}
