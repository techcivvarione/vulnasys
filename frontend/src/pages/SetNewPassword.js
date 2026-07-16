import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api/client";

// New in Phase 1 (audit Section 6.1 / 17.1): every account -- bootstrap
// admin or admin-invited user -- now starts with must_set_password=true
// and a random temporary password instead of a hardcoded default. This
// screen is the missing piece that lets a real user actually complete
// that flow through the UI (previously there was no frontend route that
// ever called POST /auth/set-password).
export default function SetNewPassword({ user, setUser }) {
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const submit = async (e) => {
    e.preventDefault();
    setError("");

    if (newPassword.length < 8) {
      setError("Password must be at least 8 characters");
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("Passwords do not match");
      return;
    }

    setLoading(true);
    try {
      await api.post("/auth/set-password", { new_password: newPassword });
      const res = await api.get("/auth/me");
      setUser(res.data);
      navigate("/");
    } catch (err) {
      setError(
        err?.response?.data?.detail || "Could not set password. Try again."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      style={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        background: "#000",
      }}
    >
      <form
        onSubmit={submit}
        style={{
          width: 380,
          padding: 30,
          borderRadius: 12,
          background: "#0b0b0b",
          border: "1px solid #1f1f1f",
          boxShadow: "0 20px 60px rgba(0,0,0,0.6)",
        }}
      >
        <h2 style={{ textAlign: "center", marginBottom: 8, color: "#fff" }}>
          Set a New Password
        </h2>
        <p
          style={{
            textAlign: "center",
            marginBottom: 24,
            color: "#9a9a9a",
            fontSize: 13,
          }}
        >
          {user?.email
            ? `Signed in as ${user.email}. `
            : ""}
          Your account was created with a temporary password. Choose a new
          one to continue.
        </p>

        <input
          type="password"
          value={newPassword}
          onChange={(e) => setNewPassword(e.target.value)}
          placeholder="New password"
          required
          style={inputStyle}
        />

        <input
          type="password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          placeholder="Confirm new password"
          required
          style={inputStyle}
        />

        {error && (
          <div style={{ color: "#ff7b72", fontSize: 13, marginBottom: 12 }}>
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          style={{
            width: "100%",
            padding: 12,
            marginTop: 4,
            borderRadius: 6,
            border: "none",
            cursor: loading ? "not-allowed" : "pointer",
            background: "#d4af37",
            fontWeight: 600,
          }}
        >
          {loading ? "Saving…" : "Set Password & Continue"}
        </button>
      </form>
    </div>
  );
}

const inputStyle = {
  width: "100%",
  padding: 12,
  marginBottom: 12,
  borderRadius: 6,
  border: "1px solid #333",
  background: "#111",
  color: "#fff",
};
