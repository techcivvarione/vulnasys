import api from "./client";

export async function fetchDashboardSummary() {
  const res = await api.get("/dashboard/summary");
  return res.data;
}

export async function fetchExecutiveOverview(params = {}) {
  const res = await api.get("/dashboard/executive", { params });
  return res.data;
}

export async function fetchMyWork(params = {}) {
  const res = await api.get("/dashboard/my-work", { params });
  return res.data;
}

export async function fetchTeamDashboard(params = {}) {
  const res = await api.get("/dashboard/team", { params });
  return res.data;
}

export async function exportDashboard(scope) {
  const res = await api.get("/dashboard/export", {
    params: { scope },
    responseType: "blob",
  });

  const url = window.URL.createObjectURL(new Blob([res.data]));
  const link = document.createElement("a");
  link.href = url;

  const disposition = res.headers["content-disposition"] || "";
  const match = disposition.match(/filename="?([^"]+)"?/);
  link.download = match ? match[1] : `vulnasys_dashboard_${scope}.csv`;

  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
}
