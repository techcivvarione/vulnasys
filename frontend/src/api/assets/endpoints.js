import api from "../client";

export async function fetchEndpoints(assetId, params = {}) {
  const res = await api.get(`/assets/${assetId}/endpoints/`, { params });
  return {
    data: res.data,
    total: Number(res.headers["x-total-count"] ?? res.data.length),
  };
}

export async function createEndpoint(assetId, payload) {
  const res = await api.post(`/assets/${assetId}/endpoints/`, payload);
  return res.data;
}

export async function updateEndpoint(assetId, endpointId, payload) {
  const res = await api.patch(`/assets/${assetId}/endpoints/${endpointId}`, payload);
  return res.data;
}

export async function deleteEndpoint(assetId, endpointId) {
  await api.delete(`/assets/${assetId}/endpoints/${endpointId}`);
}
