import axios from "axios";

const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || "http://localhost:8000",
  withCredentials: true,
});

// Fix (audit Section 6.1 / 8): attach the CSRF token on every mutating
// request. The backend issues a JS-readable `vulnasys_csrf` cookie on
// login/set-password; we read it here and echo it back in the
// X-CSRF-Token header (double-submit-cookie pattern), so the backend can
// verify the request originated from our own frontend.
function getCookie(name) {
  const match = document.cookie.match(
    new RegExp("(^| )" + name + "=([^;]+)")
  );
  return match ? decodeURIComponent(match[2]) : null;
}

api.interceptors.request.use((config) => {
  const method = (config.method || "get").toLowerCase();
  if (method !== "get" && method !== "head" && method !== "options") {
    const csrfToken = getCookie("vulnasys_csrf");
    if (csrfToken) {
      config.headers["X-CSRF-Token"] = csrfToken;
    }
  }
  return config;
});

export default api;
