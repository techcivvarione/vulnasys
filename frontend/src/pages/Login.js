import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api/client";

export default function Login({ setUser }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      // 1️⃣ Login (sets HTTP-only session cookie)
      await api.post("/auth/login", null, {
        params: { email, password },
      });

      // 2️⃣ Fetch logged-in user/session info
      // ✅ THIS IS THE CORRECT ENDPOINT
      const res = await api.get("/auth/me");
      setUser(res.data);

      // 3️⃣ Redirect to dashboard PAGE (frontend route)
      navigate("/");
    } catch (err) {
      console.error("Login failed", err);
      alert("Invalid email or password");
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

        <button
          type="submit"
          disabled={loading}
          style={{
            width: "100%",
            padding: 12,
            marginTop: 16,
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
