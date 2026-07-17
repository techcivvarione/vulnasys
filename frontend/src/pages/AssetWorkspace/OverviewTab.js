import { useEffect, useState } from "react";
import Panel from "../../components/Panel";
import { colors, spacing } from "../../theme/tokens";
import { updateAsset } from "../../api/assets/core";
import { getUsers } from "../../api/users";
import {
  primaryButtonStyle,
  ghostButtonStyle,
  inputStyle,
  Pill,
  criticalityTone,
  EmptyState,
} from "./shared";

const CRITICALITY_OPTIONS = ["Critical", "High", "Medium", "Low"];
const STATUS_OPTIONS = ["Active", "Under Review", "Retired"];

export default function OverviewTab({ asset, overview, isElevated, onAssetChanged }) {
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");
  const [users, setUsers] = useState([]);
  const [form, setForm] = useState(() => toFormState(asset, overview));

  useEffect(() => {
    setForm(toFormState(asset, overview));
  }, [asset, overview]);

  useEffect(() => {
    if (!isElevated) return;
    getUsers()
      .then((res) => setUsers(res.data || []))
      .catch(() => setUsers([]));
  }, [isElevated]);

  function toFormState(a, o) {
    return {
      environment: a.environment || "",
      business_criticality: o.business_criticality,
      owner_id: o.owner_id || "",
      status: o.status,
    };
  }

  async function handleSave(e) {
    e.preventDefault();
    setSaving(true);
    setFormError("");
    try {
      await updateAsset(asset.id, {
        environment: form.environment || null,
        business_criticality: form.business_criticality,
        owner_id: form.owner_id ? Number(form.owner_id) : null,
        status: form.status,
      });
      setEditing(false);
      onAssetChanged();
    } catch (err) {
      setFormError(err?.response?.data?.detail || "Unable to save changes.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div style={{ display: "grid", gap: spacing.lg }}>
      <Panel title="Asset Details">
        {!editing ? (
          <div style={{ display: "grid", gap: spacing.sm }}>
            <DetailRow label="Asset Name" value={asset.name} />
            <DetailRow label="Host / IP" value={asset.identifier} />
            <DetailRow label="Environment" value={asset.environment || "—"} />
            <DetailRow
              label="Business Criticality"
              value={<Pill tone={criticalityTone(overview.business_criticality)}>{overview.business_criticality}</Pill>}
            />
            <DetailRow label="Owner" value={overview.owner_username || "Unassigned"} />
            <DetailRow label="Status" value={<Pill tone="info">{overview.status}</Pill>} />
            <DetailRow label="Risk Score" value={String(overview.risk_score)} />
            <DetailRow
              label="Open Findings"
              value={
                overview.open_findings_count === null
                  ? "Not yet available (Findings integration is out of scope for this module)"
                  : String(overview.open_findings_count)
              }
            />
            {isElevated && (
              <div style={{ marginTop: spacing.sm }}>
                <button style={primaryButtonStyle} onClick={() => setEditing(true)}>Edit</button>
              </div>
            )}
          </div>
        ) : (
          <form onSubmit={handleSave} style={{ display: "grid", gap: spacing.sm, maxWidth: 420 }}>
            <label style={fieldLabelStyle}>Environment</label>
            <input
              style={inputStyle}
              value={form.environment}
              onChange={(e) => setForm({ ...form, environment: e.target.value })}
              placeholder="e.g. Production"
            />

            <label style={fieldLabelStyle}>Business Criticality</label>
            <select
              style={inputStyle}
              value={form.business_criticality}
              onChange={(e) => setForm({ ...form, business_criticality: e.target.value })}
            >
              {CRITICALITY_OPTIONS.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>

            <label style={fieldLabelStyle}>Owner</label>
            <select
              style={inputStyle}
              value={form.owner_id}
              onChange={(e) => setForm({ ...form, owner_id: e.target.value })}
            >
              <option value="">Unassigned</option>
              {users.map((u) => <option key={u.id} value={u.id}>{u.username}</option>)}
            </select>

            <label style={fieldLabelStyle}>Status</label>
            <select
              style={inputStyle}
              value={form.status}
              onChange={(e) => setForm({ ...form, status: e.target.value })}
            >
              {STATUS_OPTIONS.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>

            {formError && <div style={{ color: colors.critical, fontSize: 12 }}>{formError}</div>}

            <div style={{ display: "flex", gap: spacing.sm }}>
              <button type="submit" style={primaryButtonStyle} disabled={saving}>
                {saving ? "Saving..." : "Save"}
              </button>
              <button type="button" style={ghostButtonStyle} onClick={() => setEditing(false)}>
                Cancel
              </button>
            </div>
          </form>
        )}
      </Panel>

      <Panel title="Counts">
        <div className="aw-stats-grid">
          <StatCard label="Technologies" value={overview.technology_count} />
          <StatCard label="Services" value={overview.service_count} />
          <StatCard label="Endpoints" value={overview.endpoint_count} />
          <StatCard label="Evidence" value={overview.evidence_count} />
          <StatCard label="Screenshots" value={overview.screenshot_count} />
        </div>
      </Panel>

      <Panel title="Recent Activity">
        {overview.recent_activity.length === 0 ? (
          <EmptyState>No activity recorded yet.</EmptyState>
        ) : (
          <div style={{ display: "grid", gap: spacing.xs }}>
            {overview.recent_activity.map((a, i) => (
              <div key={i} style={{ fontSize: 13, color: colors.textMuted, display: "flex", justifyContent: "space-between" }}>
                <span>
                  <span style={{ color: colors.text }}>{a.actor_username || "System"}</span> — {a.action}
                </span>
                <span>{new Date(a.created_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
        )}
      </Panel>
    </div>
  );
}

function DetailRow({ label, value }) {
  return (
    <div style={{ display: "grid", gridTemplateColumns: "160px 1fr", gap: spacing.md }}>
      <span style={{ color: colors.textMuted, fontSize: 13 }}>{label}</span>
      <span style={{ fontSize: 13 }}>{value}</span>
    </div>
  );
}

function StatCard({ label, value }) {
  return (
    <div className="aw-stat-card">
      <div className="aw-stat-value">{value}</div>
      <div className="aw-stat-label">{label}</div>
    </div>
  );
}

const fieldLabelStyle = { fontSize: 12, color: colors.textMuted, marginBottom: -4 };
