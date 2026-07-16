import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api/client";

export default function Login({ setUser }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      // Fix (audit Section 6.1 / 8): credentials now travel as a JSON
      // request body instead of URL query parameters.
      await api.post("/auth/login", { email, password });

      const res = await api.get("/auth/me");
      setUser(res.data);

      // Fresh/rotated accounts must set a real password before doing
      // anything else -- ProtectedRoute also enforces this, but redirect
      // straight there to skip a bounce through "/".
      if (res.data.must_set_password) {
        navigate("/set-password");
      } else {
        navigate("/");
      }
    } catch (err) {
      console.error("Login failed", err);
      setError("Invalid email or password");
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
          width: 360,
          padding: 30,
          borderRadius: 12,
          background: "#0b0b0b",
          border: "1px solid #1f1f1f",
          boxShadow: "0 20px 60px rgba(0,0,0,0.6)",
        }}
      >
        <h2
          style={{
            textAlign: "center",
            marginBottom: 24,
            color: "#fff",
          }}
        >
          VULNASYS Login
        </h2>

        <input
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Email (@civvarione.com)"
          required
          style={inputStyle}
        />

        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="Password"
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
          {loading ? "Logging in…" : "Login"}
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
