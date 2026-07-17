import api from "../client";

/* Deterministic, formula-based -- explicitly NOT AI. See
   backend app/services/assets/risk_service.py for the weighting table. */
export async function fetchRiskScore(assetId) {
  const res = await api.get(`/assets/${assetId}/risk-score/`);
  return res.data;
}
