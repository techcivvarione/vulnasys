import { useEffect, useState } from "react";
import api from "../api/client";
import DashboardLayout from "../layouts/DashboardLayout";
import Panel from "../components/Panel";

export default function Profile({ user, setUser }) {
  const [me, setMe] = useState(null);
  const [loading, setLoading] = useState(true);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    api.get("/auth/me")
      .then((res) => {
        setMe(res.data);
        setLoading(false);
      })
      .catch(() => {
        setLoading(false);
      });
  }, []);

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess("");

    if (newPassword !== confirmPassword) {
      setError("New passwords do not match");
      return;
    }

    try {
      await api.post("/auth/change-password", {
        current_password: currentPassword,
        new_password: newPassword,
      });

      setSuccess("Password updated successfully");
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
    } catch (err) {
      setError("Password update failed");
    }
  };

  if (loading) return <DashboardLayout><div>Loading...</div></DashboardLayout>;

  return (
    <DashboardLayout user={user} setUser={setUser}>
      <h1>Profile</h1>

      {/* BASIC INFO */}
      <Panel title="User Information">
        <div style={{ display: "grid", gap: 12, maxWidth: 420 }}>
          <div>
            <strong>Name</strong>
            <div className="project-sub">{me?.username}</div>
          </div>

          <div>
            <strong>Email</strong>
            <div className="project-sub">{me?.email}</div>
          </div>

          <div>
            <strong>Role</strong>
            <div className="project-sub">{me?.role?.name}</div>
          </div>
        </div>
      </Panel>

      {/* CHANGE PASSWORD */}
      <Panel title="Change Password">
        <form
          onSubmit={handlePasswordChange}
          style={{ display: "grid", gap: 12, maxWidth: 420 }}
        >
          <input
            className="gold-input"
            type="password"
            placeholder="Current password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            required
          />

          <input
            className="gold-input"
            type="password"
            placeholder="New password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            required
          />

          <input
            className="gold-input"
            type="password"
            placeholder="Confirm new password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            required
          />

          {error && <div style={{ color: "#ff7b72" }}>{error}</div>}
          {success && <div style={{ color: "#3fb950" }}>{success}</div>}

          <button className="gold-btn" type="submit">
            Update Password
          </button>
        </form>
      </Panel>
    </DashboardLayout>
  );
}
