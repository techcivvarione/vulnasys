import { useCallback, useEffect, useState } from "react";
import Panel from "../../components/Panel";
import { colors, spacing } from "../../theme/tokens";
import { fetchAuthentication, createAuthentication, updateAuthentication, deleteAuthentication } from "../../api/assets/authentication";
import { LoadingState, ErrorState, EmptyState, Pill, primaryButtonStyle, ghostButtonStyle, dangerButtonStyle, inputStyle } from "./shared";

const AUTH_TYPES = ["Form", "Basic", "OAuth2", "SAML", "API Key", "Custom"];
const EMPTY_FORM = { login_url: "", auth_type: "Form", roles: "", test_accounts: "", mfa_enabled: false, notes: "" };

/* Test accounts are entered as "username:role, username:role" and parsed
   into the metadata-only shape the backend expects -- there is no
   password/secret field anywhere in this form, by design. */
function parseTestAccounts(raw) {
  return raw
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean)
    .map((entry) => {
      const [username, role] = entry.split(":").map((s) => s.trim());
      return { username, role: role || null };
    });
}

function formatTestAccounts(accounts) {
  return (accounts || []).map((a) => (a.role ? `${a.username}:${a.role}` : a.username)).join(", ");
}

export default function AuthenticationTab({ asset, isElevated }) {
  const [items, setItems] = useState(null);
  const [error, setError] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editingId, setEditingId] = useState(null);
  const [formError, setFormError] = useState("");

  const load = useCallback(() => {
    setError(false);
    fetchAuthentication(asset.id).then(setItems).catch(() => setError(true));
  }, [asset.id]);

  useEffect(() => { load(); }, [load]);

  async function handleSubmit(e) {
    e.preventDefault();
    setFormError("");
    const payload = {
      login_url: form.login_url || null,
      auth_type: form.auth_type,
      roles: form.roles ? form.roles.split(",").map((r) => r.trim()).filter(Boolean) : null,
      test_accounts: form.test_accounts ? parseTestAccounts(form.test_accounts) : null,
      mfa_enabled: form.mfa_enabled,
      notes: form.notes || null,
    };
    try {
      if (editingId) await updateAuthentication(asset.id, editingId, payload);
      else await createAuthentication(asset.id, payload);
      setForm(EMPTY_FORM);
      setEditingId(null);
      setShowForm(false);
      load();
    } catch (err) {
      setFormError(err?.response?.data?.detail || "Unable to save authentication record.");
    }
  }

  function startEdit(item) {
    setForm({
      login_url: item.login_url || "", auth_type: item.auth_type,
      roles: (item.roles || []).join(", "), test_accounts: formatTestAccounts(item.test_accounts),
      mfa_enabled: item.mfa_enabled, notes: item.notes || "",
    });
    setEditingId(item.id);
    setShowForm(true);
  }

  async function handleDelete(id) {
    if (!window.confirm("Remove this authentication record?")) return;
    await deleteAuthentication(asset.id, id);
    load();
  }

  return (
    <Panel title="Authentication">
      <div style={{ color: colors.textMuted, fontSize: 12, marginBottom: spacing.sm }}>
        Metadata only. Credentials are never stored here — record test account usernames and roles for
        engagement tracking, keep the actual secret in your own password manager.
      </div>

      {isElevated && (
        <div style={{ marginBottom: spacing.md }}>
          <button style={primaryButtonStyle} onClick={() => { setForm(EMPTY_FORM); setEditingId(null); setShowForm((s) => !s); }}>
            {showForm ? "Cancel" : "+ Add Authentication Surface"}
          </button>
        </div>
      )}

      {showForm && (
        <form onSubmit={handleSubmit} style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: spacing.sm, marginBottom: spacing.md }}>
          <input style={inputStyle} placeholder="Login URL" value={form.login_url} onChange={(e) => setForm({ ...form, login_url: e.target.value })} />
          <select style={inputStyle} value={form.auth_type} onChange={(e) => setForm({ ...form, auth_type: e.target.value })}>
            {AUTH_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <input style={inputStyle} placeholder="Roles (comma-separated)" value={form.roles} onChange={(e) => setForm({ ...form, roles: e.target.value })} />
          <input style={inputStyle} placeholder="Test accounts (username:role, ...)" value={form.test_accounts} onChange={(e) => setForm({ ...form, test_accounts: e.target.value })} />
          <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12, color: colors.textMuted }}>
            <input type="checkbox" checked={form.mfa_enabled} onChange={(e) => setForm({ ...form, mfa_enabled: e.target.checked })} />
            MFA Enabled
          </label>
          <input style={inputStyle} placeholder="Notes" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
          <button type="submit" style={primaryButtonStyle}>{editingId ? "Save" : "Add"}</button>
          {formError && <div style={{ gridColumn: "1 / -1", color: colors.critical, fontSize: 12 }}>{formError}</div>}
        </form>
      )}

      {error && <ErrorState onRetry={load} />}
      {!error && items === null && <LoadingState />}
      {!error && items && items.length === 0 && <EmptyState>No authentication surfaces recorded yet.</EmptyState>}
      {!error && items && items.length > 0 && (
        <div style={{ display: "grid", gap: spacing.sm }}>
          {items.map((a) => (
            <div key={a.id} className="aw-card">
              <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: spacing.sm }}>
                <div>
                  <strong>{a.auth_type}</strong>{" "}
                  {a.login_url && <span style={{ color: colors.textMuted, fontSize: 13 }}>— {a.login_url}</span>}
                </div>
                <Pill tone={a.mfa_enabled ? "low" : "critical"}>{a.mfa_enabled ? "MFA Enabled" : "No MFA"}</Pill>
              </div>
              {a.roles?.length > 0 && <div style={{ fontSize: 12, color: colors.textMuted, marginTop: spacing.xs }}>Roles: {a.roles.join(", ")}</div>}
              {a.test_accounts?.length > 0 && (
                <div style={{ fontSize: 12, color: colors.textMuted, marginTop: spacing.xs }}>
                  Test accounts: {formatTestAccounts(a.test_accounts)}
                </div>
              )}
              {a.notes && <div style={{ fontSize: 12, color: colors.textMuted, marginTop: spacing.xs }}>{a.notes}</div>}
              {isElevated && (
                <div style={{ display: "flex", gap: spacing.xs, marginTop: spacing.sm }}>
                  <button style={ghostButtonStyle} onClick={() => startEdit(a)}>Edit</button>
                  <button style={dangerButtonStyle} onClick={() => handleDelete(a.id)}>Delete</button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </Panel>
  );
}
