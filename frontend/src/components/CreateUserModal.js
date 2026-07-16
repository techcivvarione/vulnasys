import { useState } from "react";
import { createUser } from "../api/users";

export default function CreateUserModal({ onClose, onCreated }) {
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("Analyst");
  const [error, setError] = useState("");
  const [created, setCreated] = useState(null); // { email, temporary_password }

  const submit = async () => {
    setError("");
    try {
      const res = await createUser({ email, role });
      // The backend now generates a random one-time password per account
      // instead of a hardcoded default (audit Section 6.1) and returns it
      // once, here, since there's no email delivery system yet -- the
      // admin is responsible for relaying it to the new user out of band.
      setCreated({
        email: res.data.email,
        temporaryPassword: res.data.temporary_password,
      });
      onCreated();
    } catch (err) {
      setError(err?.response?.data?.detail || "Could not create user.");
    }
  };

  if (created) {
    return (
      <div className="modal">
        <h3>User Created</h3>
        <p style={{ fontSize: 13 }}>
          Share this temporary password with <strong>{created.email}</strong>{" "}
          through a secure channel. It will not be shown again, and they
          will be required to set a new password on first login.
        </p>
        <div
          style={{
            fontFamily: "monospace",
            fontSize: 14,
            padding: "10px 12px",
            background: "#111",
            border: "1px solid #333",
            borderRadius: 6,
            marginTop: 8,
            wordBreak: "break-all",
          }}
        >
          {created.temporaryPassword}
        </div>
        <div style={{ marginTop: "16px" }}>
          <button onClick={onClose}>Done</button>
        </div>
      </div>
    );
  }

  return (
    <div className="modal">
      <h3>Create User</h3>

      <input
        placeholder="Email"
        value={email}
        onChange={e => setEmail(e.target.value)}
      />

      <select value={role} onChange={e => setRole(e.target.value)}>
        <option>Admin</option>
        <option>Team Lead</option>
        <option>Project Manager</option>
        <option>Analyst</option>
      </select>

      {error && (
        <div style={{ color: "#ff7b72", fontSize: 13, marginTop: 8 }}>
          {error}
        </div>
      )}

      <div style={{ marginTop: "12px" }}>
        <button onClick={submit}>Create</button>
        <button onClick={onClose}>Cancel</button>
      </div>
    </div>
  );
}
