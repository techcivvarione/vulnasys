import api from "../client";

/* ---------------- Core Asset CRUD (pre-existing contract preserved) ---------------- */

export async function fetchAssets(params = {}) {
  const res = await api.get("/assets/", { params });
  return {
    data: res.data,
    total: Number(res.headers["x-total-count"] ?? res.data.length),
  };
}

export async function fetchAsset(id) {
  const res = await api.get(`/assets/${id}`);
  return res.data;
}

export async function createAsset(payload) {
  const res = await api.post("/assets/", payload);
  return res.data;
}

export async function updateAsset(id, payload) {
  const res = await api.patch(`/assets/${id}`, payload);
  return res.data;
}

export async function fetchAssetOverview(id) {
  const res = await api.get(`/assets/${id}/overview`);
  return res.data;
}
