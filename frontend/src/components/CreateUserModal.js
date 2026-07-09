import { useState } from "react";
import { createUser } from "../api/users";

export default function CreateUserModal({ onClose, onCreated }) {
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("Analyst");

  const submit = async () => {
    await createUser({ email, role });
    onCreated();
    onClose();
  };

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

      <div style={{ marginTop: "12px" }}>
        <button onClick={submit}>Create</button>
        <button onClick={onClose}>Cancel</button>
      </div>
    </div>
  );
}
