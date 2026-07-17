import api from "../client";

/* Flat, asset-level Parameters tab (spans every endpoint). */
export async function fetchAssetParameters(assetId) {
  const res = await api.get(`/assets/${assetId}/parameters`);
  return res.data;
}

/* Nested, per-endpoint parameter CRUD (used from the Endpoints tab). */
export async function fetchEndpointParameters(assetId, endpointId) {
  const res = await api.get(`/assets/${assetId}/endpoints/${endpointId}/parameters`);
  return res.data;
}

export async function createParameter(assetId, endpointId, payload) {
  const res = await api.post(`/assets/${assetId}/endpoints/${endpointId}/parameters`, payload);
  return res.data;
}

export async function updateParameter(assetId, endpointId, parameterId, payload) {
  const res = await api.patch(
    `/assets/${assetId}/endpoints/${endpointId}/parameters/${parameterId}`,
    payload
  );
  return res.data;
}

export async function deleteParameter(assetId, endpointId, parameterId) {
  await api.delete(`/assets/${assetId}/endpoints/${endpointId}/parameters/${parameterId}`);
}
