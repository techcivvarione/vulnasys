import api from "../client";

/* Honest placeholder -- Findings integration is explicitly out of scope
   for Module 4 (see backend app/api/assets/findings.py). Returns
   { available: false, count: null, items: [], message } rather than a
   dummy zero. */
export async function fetchFindingsPlaceholder(assetId) {
  const res = await api.get(`/assets/${assetId}/findings/`);
  return res.data;
}
