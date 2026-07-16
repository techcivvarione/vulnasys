import { useState, useEffect } from "react";
import api from "../api/client";

export default function useAuth() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  // fetch current user from backend
  const fetchMe = async () => {
    try {
      const res = await api.get("/auth/me");
      setUser(res.data);
    } catch (err) {
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMe();
  }, []);

  const login = async (email, password) => {
    // Fix (audit Section 6.1 / 8): credentials now go in the JSON body,
    // not the URL query string, so they never end up in access logs or
    // browser history.
    await api.post("/auth/login", { email, password });
    await fetchMe(); // always sync user state
  };

  const logout = async () => {
    await api.post("/auth/logout");
    setUser(null);
  };

  return { user, login, logout, loading };
}
