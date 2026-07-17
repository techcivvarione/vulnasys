import api from "../client";

/* Timeline and Activity are the same audit_log-derived feed on the
   backend (see app/api/assets/timeline.py) -- both exposed here since the
   module spec lists them as separate tabs. */

export async function fetchTimeline(assetId, params = {}) {
  const res = await api.get(`/assets/${assetId}/timeline`, { params });
  return {
    data: res.data,
    total: Number(res.headers["x-total-count"] ?? res.data.length),
  };
}

export async function fetchActivity(assetId, params = {}) {
  const res = await api.get(`/assets/${assetId}/activity`, { params });
  return {
    data: res.data,
    total: Number(res.headers["x-total-count"] ?? res.data.length),
  };
}
