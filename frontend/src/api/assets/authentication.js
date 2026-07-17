import api from "../client";

/* Metadata only -- there is no password/secret field anywhere on this
   contract, by design (see backend app/models/asset_authentication.py). */

export async function fetchAuthentication(assetId) {
  const res = await api.get(`/assets/${assetId}/authentication/`);
  return res.data;
}

export async function createAuthentication(assetId, payload) {
  const res = await api.post(`/assets/${assetId}/authentication/`, payload);
  return res.data;
}

export async function updateAuthentication(assetId, authId, payload) {
  const res = await api.patch(`/assets/${assetId}/authentication/${authId}`, payload);
  return res.data;
}

export async function deleteAuthentication(assetId, authId) {
  await api.delete(`/assets/${assetId}/authentication/${authId}`);
}
