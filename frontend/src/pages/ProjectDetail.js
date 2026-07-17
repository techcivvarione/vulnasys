import { useEffect, useState, useCallback } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import DashboardLayout from "../layouts/DashboardLayout";
import Panel from "../components/Panel";
import { colors, spacing, radius } from "../theme/tokens";
import {
  fetchProject,
  updateProject,
  archiveProject,
  restoreProject,
  fetchScope,
  updateScope,
  lockScope,
  unlockScope,
  addScopeException,
  removeScopeException,
  fetchTeam,
  addTeamMember,
  updateTeamMember,
  removeTeamMember,
  fetchMilestones,
  createMilestone,
  updateMilestone,
  deleteMilestone,
  fetchChecklist,
  fetchChecklistCoverage,
  createChecklistItem,
  updateChecklistItem,
  deleteChecklistItem,
  fetchComments,
  createComment,
  updateComment,
  resolveComment,
  unresolveComment,
  deleteComment,
  fetchClosureReadiness,
  fetchClosureSummary,
  closeProject,
  reopenProject,
  recordSignoff,
} from "../api/projects";
import { getUsers } from "../api/users";

const FULL_ACCESS_ROLES = ["Admin", "Team Lead", "Project Manager"];
const STATUSES = ["Active", "On Hold", "Closed"];
const ENGAGEMENT_TYPES = ["Black Box", "Grey Box", "White Box"];
const METHODOLOGY_STANDARDS = ["OWASP WSTG", "PTES", "OSSTMM", "NIST", "MITRE ATT&CK"];
const TEAM_ROLES = ["Lead", "Tester", "Reviewer"];
const MILESTONE_PHASES = ["Recon", "Testing", "Reporting", "Retest"];
const MILESTONE_STATUSES = ["Not Started", "In Progress", "Done"];
const CHECKLIST_STATUSES = ["Not Started", "In Progress", "Done", "N/A"];

const STATUS_COLOR = {
  Active: colors.low,
  "On Hold": colors.medium,
  Closed: colors.textMuted,
};

const TABS = [
  { key: "overview", label: "Overview" },
  { key: "scope", label: "Scope & ROE" },
  { key: "team", label: "Team" },
  { key: "milestones", label: "Timeline" },
  { key: "checklist", label: "Checklist" },
  { key: "comments", label: "Comments" },
  { key: "closure", label: "Closure & Settings" },
];

export default function ProjectDetail({ user, setUser }) {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const isElevated = FULL_ACCESS_ROLES.includes(user?.role);
  // An Analyst can only ever reach this page (project-access gate) if
  // they're an assigned team member -- so any Analyst who successfully
  // loaded the page is safe to treat as "assigned" for edit-visibility
  // purposes without an extra round-trip.
  const canEditChecklist = isElevated || user?.role === "Analyst";

  const [project, setProject] = useState(null);
  const [error, setError] = useState(false);
  const [notFound, setNotFound] = useState(false);
  const [forbidden, setForbidden] = useState(false);
  const [tab, setTab] = useState("overview");

  const loadProject = useCallback(() => {
    setError(false);
    setNotFound(false);
    setForbidden(false);
    fetchProject(projectId)
      .then(setProject)
      .catch((err) => {
        const status = err?.response?.status;
        if (status === 404) setNotFound(true);
        else if (status === 403) setForbidden(true);
        else setError(true);
      });
  }, [projectId]);

  useEffect(() => {
    setProject(null);
    loadProject();
  }, [loadProject]);

  if (notFound) {
    return (
      <DashboardLayout user={user} setUser={setUser}>
        <Panel title="Project Not Found">
          <div style={{ color: colors.textMuted, marginBottom: spacing.md }}>
            This project does not exist.
          </div>
          <Link to="/projects" style={{ color: colors.gold }}>
            &larr; Back to Projects
          </Link>
        </Panel>
      </DashboardLayout>
    );
  }

  if (forbidden) {
    return (
      <DashboardLayout user={user} setUser={setUser}>
        <Panel title="Project">
          <div style={{ color: colors.textMuted, marginBottom: spacing.md }}>
            You are not assigned to this project.
          </div>
          <Link to="/projects" style={{ color: colors.gold }}>
            &larr; Back to Projects
          </Link>
        </Panel>
      </DashboardLayout>
    );
  }

  if (error) {
    return (
      <DashboardLayout user={user} setUser={setUser}>
        <Panel title="Project">
          <div style={{ color: colors.textMuted, marginBottom: spacing.md }}>
            Unable to load this project. This may be a temporary network or server issue.
          </div>
          <button onClick={loadProject} style={primaryButtonStyle}>
            Retry
          </button>
        </Panel>
      </DashboardLayout>
    );
  }

  if (!project) {
    return (
      <DashboardLayout user={user} setUser={setUser}>
        <Panel title="Project">
          <div style={{ color: colors.textMuted }}>Loading...</div>
        </Panel>
      </DashboardLayout>
    );
  }

  return (
    <DashboardLayout user={user} setUser={setUser}>
      <DetailStyles />

      <div style={{ marginBottom: spacing.sm }}>
        <Link to="/projects" style={{ color: colors.textMuted, fontSize: 13 }}>
          &larr; Back to Projects
        </Link>
      </div>

      <ProjectHeader project={project} isElevated={isElevated} onChanged={loadProject} navigate={navigate} />

      <div className="vulnasys-detail-tabs" style={{ margin: `${spacing.lg}px 0` }}>
        {TABS.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={tab === t.key ? "vulnasys-tab active" : "vulnasys-tab"}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "overview" && (
        <OverviewTab project={project} isElevated={isElevated} onChanged={loadProject} navigate={navigate} />
      )}
      {tab === "scope" && <ScopeTab projectId={project.id} isElevated={isElevated} />}
      {tab === "team" && <TeamTab projectId={project.id} isElevated={isElevated} />}
      {tab === "milestones" && <MilestonesTab projectId={project.id} isElevated={isElevated} />}
      {tab === "checklist" && <ChecklistTab projectId={project.id} canEdit={canEditChecklist} />}
      {tab === "comments" && <CommentsTab projectId={project.id} currentUser={user} />}
      {tab === "closure" && (
        <ClosureTab project={project} isElevated={isElevated} onChanged={loadProject} />
      )}
    </DashboardLayout>
  );
}

/* ==================== HEADER ==================== */

function ProjectHeader({ project, isElevated, onChanged, navigate }) {
  const [busy, setBusy] = useState(false);

  async function handleArchive() {
    setBusy(true);
    try {
      await archiveProject(project.id);
      onChanged();
    } finally {
      setBusy(false);
    }
  }

  async function handleRestore() {
    setBusy(true);
    try {
      await restoreProject(project.id);
      onChanged();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: spacing.md }}>
      <div>
        <h1 style={{ margin: 0 }}>
          {project.name}
          {project.at_risk && (
            <span className="vulnasys-at-risk-badge" title="Findings-to-close velocity vs. days remaining">
              At Risk
            </span>
          )}
        </h1>
        <div style={{ display: "flex", gap: spacing.sm, alignItems: "center", marginTop: spacing.xs, flexWrap: "wrap" }}>
          <StatusBadge status={project.status} archived={!!project.deleted_at} />
          <span style={{ color: colors.textMuted, fontSize: 13 }}>{project.client_name}</span>
          {project.engagement_type && <span style={{ color: colors.textMuted, fontSize: 13 }}>{project.engagement_type}</span>}
          {project.methodology_standard && <span style={{ color: colors.textMuted, fontSize: 13 }}>{project.methodology_standard}</span>}
        </div>
      </div>

      <div style={{ display: "flex", gap: spacing.sm }}>
        <button onClick={() => navigate(`/projects/${project.id}/assets`)} style={rowActionButtonStyle}>
          View Assets &amp; Findings &rarr;
        </button>
        {isElevated && (
          project.deleted_at ? (
            <button onClick={handleRestore} disabled={busy} style={primaryButtonStyle}>
              {busy ? "Restoring..." : "Restore"}
            </button>
          ) : (
            <button onClick={handleArchive} disabled={busy} style={dangerButtonStyle}>
              {busy ? "Archiving..." : "Archive"}
            </button>
          )
        )}
      </div>
    </div>
  );
}

/* ==================== OVERVIEW TAB ==================== */

function OverviewTab({ project, isElevated, onChanged, navigate }) {
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState(() => toFormState(project));
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");

  function toFormState(p) {
    return {
      name: p.name,
      client_name: p.client_name,
      environment: p.environment,
      status: p.status,
      start_date: p.start_date || "",
      end_date: p.end_date || "",
      engagement_type: p.engagement_type || "",
      methodology_standard: p.methodology_standard || "",
      team_lead: p.team_lead || "",
      project_owner: p.project_owner || "",
    };
  }

  function startEdit() {
    setForm(toFormState(project));
    setFormError("");
    setEditing(true);
  }

  async function handleSave(e) {
    e.preventDefault();
    setSaving(true);
    setFormError("");
    try {
      await updateProject(project.id, {
        ...form,
        end_date: form.end_date || null,
        engagement_type: form.engagement_type || null,
        methodology_standard: form.methodology_standard || null,
        team_lead: form.team_lead || null,
        project_owner: form.project_owner || null,
      });
      setEditing(false);
      onChanged();
    } catch (err) {
      setFormError(err?.response?.data?.detail || "Could not update project.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div style={{ display: "grid", gap: spacing.lg }}>
      <div className="vulnasys-stats-grid">
        <StatCard label="Open Findings" value={project.open_findings_count} color={project.open_findings_count > 0 ? colors.high : colors.low} />
        <StatCard label="Checklist Coverage" value={`${project.checklist_coverage_pct}%`} color={colors.gold} />
        <StatCard label="Team Size" value={project.team_size} />
        <StatCard label="Status" value={project.status} color={STATUS_COLOR[project.status]} />
      </div>

      <Panel title="Details">
        {!editing ? (
          <>
            <dl className="vulnasys-detail-list">
              <dt>Name</dt>
              <dd>{project.name}</dd>
              <dt>Client</dt>
              <dd>{project.client_name}</dd>
              <dt>Environment</dt>
              <dd>{project.environment}</dd>
              <dt>Engagement Type</dt>
              <dd>{project.engagement_type || "—"}</dd>
              <dt>Methodology</dt>
              <dd>{project.methodology_standard || "—"}</dd>
              <dt>Team Lead</dt>
              <dd>{project.team_lead || "—"}</dd>
              <dt>Project Owner</dt>
              <dd>{project.project_owner || "—"}</dd>
              <dt>Start / End</dt>
              <dd>
                {project.start_date || "—"}
                {project.end_date ? ` → ${project.end_date}` : ""}
              </dd>
              <dt>Created</dt>
              <dd>{project.created_at ? new Date(project.created_at).toLocaleString() : "—"}</dd>
            </dl>
            {isElevated && !project.deleted_at && (
              <button onClick={startEdit} style={{ ...primaryButtonStyle, marginTop: spacing.md }}>
                Edit
              </button>
            )}
          </>
        ) : (
          <form onSubmit={handleSave} style={{ display: "grid", gap: spacing.sm, maxWidth: 480 }}>
            <label style={fieldLabelStyle}>Name *</label>
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} style={inputStyle} required />

            <label style={fieldLabelStyle}>Client Name *</label>
            <input value={form.client_name} onChange={(e) => setForm({ ...form, client_name: e.target.value })} style={inputStyle} required />

            <label style={fieldLabelStyle}>Status</label>
            <select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })} style={inputStyle}>
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>

            <label style={fieldLabelStyle}>Engagement Type</label>
            <select value={form.engagement_type} onChange={(e) => setForm({ ...form, engagement_type: e.target.value })} style={inputStyle}>
              <option value="">None</option>
              {ENGAGEMENT_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>

            <label style={fieldLabelStyle}>Methodology Standard</label>
            <select value={form.methodology_standard} onChange={(e) => setForm({ ...form, methodology_standard: e.target.value })} style={inputStyle}>
              <option value="">None</option>
              {METHODOLOGY_STANDARDS.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: spacing.sm }}>
              <div>
                <label style={fieldLabelStyle}>Start Date</label>
                <input type="date" value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} style={inputStyle} />
              </div>
              <div>
                <label style={fieldLabelStyle}>End Date</label>
                <input type="date" value={form.end_date} onChange={(e) => setForm({ ...form, end_date: e.target.value })} style={inputStyle} />
              </div>
            </div>

            <label style={fieldLabelStyle}>Team Lead (name)</label>
            <input value={form.team_lead} onChange={(e) => setForm({ ...form, team_lead: e.target.value })} style={inputStyle} />

            <label style={fieldLabelStyle}>Project Owner (name)</label>
            <input value={form.project_owner} onChange={(e) => setForm({ ...form, project_owner: e.target.value })} style={inputStyle} />

            {formError && <div style={{ color: colors.critical, fontSize: 13 }}>{formError}</div>}

            <div style={{ display: "flex", gap: spacing.sm }}>
              <button type="submit" disabled={saving} style={primaryButtonStyle}>
                {saving ? "Saving..." : "Save Changes"}
              </button>
              <button type="button" onClick={() => setEditing(false)} style={rowActionButtonStyle}>
                Cancel
              </button>
            </div>
          </form>
        )}
      </Panel>
    </div>
  );
}

/* ==================== SCOPE & ROE TAB ==================== */

function ScopeTab({ projectId, isElevated }) {
  const [scope, setScope] = useState(null);
  const [error, setError] = useState(false);
  const [editingRoe, setEditingRoe] = useState(false);
  const [roeText, setRoeText] = useState("");
  const [contactName, setContactName] = useState("");
  const [contactPhone, setContactPhone] = useState("");
  const [saving, setSaving] = useState(false);
  const [newException, setNewException] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    fetchScope(projectId)
      .then((s) => {
        setScope(s);
        setError(false);
      })
      .catch(() => setError(true));
  }, [projectId]);

  useEffect(() => {
    load();
  }, [load]);

  function startEdit() {
    setRoeText(scope.roe_text || "");
    setContactName(scope.emergency_contact_name || "");
    setContactPhone(scope.emergency_contact_phone || "");
    setEditingRoe(true);
  }

  async function handleSaveRoe(e) {
    e.preventDefault();
    setSaving(true);
    try {
      await updateScope(projectId, {
        roe_text: roeText,
        emergency_contact_name: contactName || null,
        emergency_contact_phone: contactPhone || null,
      });
      setEditingRoe(false);
      load();
    } finally {
      setSaving(false);
    }
  }

  async function handleLock() {
    setBusy(true);
    try {
      await lockScope(projectId);
      load();
    } finally {
      setBusy(false);
    }
  }

  async function handleUnlock() {
    setBusy(true);
    try {
      await unlockScope(projectId);
      load();
    } finally {
      setBusy(false);
    }
  }

  async function handleAddException(e) {
    e.preventDefault();
    if (!newException.trim()) return;
    setBusy(true);
    try {
      await addScopeException(projectId, newException.trim());
      setNewException("");
      load();
    } finally {
      setBusy(false);
    }
  }

  async function handleRemoveException(exc) {
    setBusy(true);
    try {
      await removeScopeException(projectId, exc.id);
      load();
    } finally {
      setBusy(false);
    }
  }

  if (error) {
    return (
      <Panel title="Scope & Rules of Engagement">
        <div style={{ color: colors.textMuted, marginBottom: spacing.sm }}>Unable to load scope.</div>
        <button onClick={load} style={retryButtonStyle}>
          Retry
        </button>
      </Panel>
    );
  }
  if (!scope) {
    return (
      <Panel title="Scope & Rules of Engagement">
        <div style={{ color: colors.textMuted }}>Loading...</div>
      </Panel>
    );
  }

  return (
    <div style={{ display: "grid", gap: spacing.lg }}>
      <Panel title="Rules of Engagement">
        <div style={{ marginBottom: spacing.sm }}>
          <span
            style={{
              fontSize: 12,
              fontWeight: 600,
              color: scope.roe_locked ? colors.critical : colors.low,
              border: `1px solid ${scope.roe_locked ? colors.critical : colors.low}`,
              borderRadius: radius.sm,
              padding: "2px 8px",
            }}
          >
            {scope.roe_locked ? "Locked" : "Unlocked"}
          </span>
        </div>

        {!editingRoe ? (
          <>
            <div style={{ whiteSpace: "pre-wrap", color: scope.roe_text ? colors.text : colors.textMuted, marginBottom: spacing.md }}>
              {scope.roe_text || "No ROE document yet."}
            </div>
            <dl className="vulnasys-detail-list">
              <dt>Emergency Contact</dt>
              <dd>{scope.emergency_contact_name || "—"}</dd>
              <dt>Emergency Phone</dt>
              <dd>{scope.emergency_contact_phone || "—"}</dd>
            </dl>
            {isElevated && (
              <div style={{ display: "flex", gap: spacing.sm, marginTop: spacing.md }}>
                {!scope.roe_locked && (
                  <button onClick={startEdit} style={primaryButtonStyle}>
                    Edit
                  </button>
                )}
                {scope.roe_locked ? (
                  <button onClick={handleUnlock} disabled={busy} style={rowActionButtonStyle}>
                    Unlock Scope
                  </button>
                ) : (
                  <button onClick={handleLock} disabled={busy} style={rowActionButtonStyle}>
                    Lock Scope
                  </button>
                )}
              </div>
            )}
          </>
        ) : (
          <form onSubmit={handleSaveRoe} style={{ display: "grid", gap: spacing.sm, maxWidth: 560 }}>
            <label style={fieldLabelStyle}>ROE Document</label>
            <textarea
              value={roeText}
              onChange={(e) => setRoeText(e.target.value)}
              rows={6}
              style={{ ...inputStyle, resize: "vertical", fontFamily: "inherit" }}
            />
            <label style={fieldLabelStyle}>Emergency Contact Name</label>
            <input value={contactName} onChange={(e) => setContactName(e.target.value)} style={inputStyle} />
            <label style={fieldLabelStyle}>Emergency Contact Phone</label>
            <input value={contactPhone} onChange={(e) => setContactPhone(e.target.value)} style={inputStyle} />
            <div style={{ display: "flex", gap: spacing.sm }}>
              <button type="submit" disabled={saving} style={primaryButtonStyle}>
                {saving ? "Saving..." : "Save"}
              </button>
              <button type="button" onClick={() => setEditingRoe(false)} style={rowActionButtonStyle}>
                Cancel
              </button>
            </div>
          </form>
        )}
      </Panel>

      <Panel title="In-Scope Assets">
        <AssetScopeTable assets={scope.in_scope_assets} emptyText="No in-scope assets yet." />
      </Panel>

      <Panel title="Out-of-Scope Assets">
        <AssetScopeTable assets={scope.out_of_scope_assets} emptyText="No out-of-scope assets recorded." />
      </Panel>

      <Panel title="Exceptions Log">
        {scope.exceptions.length === 0 && <div style={{ color: colors.textMuted, marginBottom: spacing.sm }}>No exceptions logged.</div>}
        <div style={{ display: "grid", gap: spacing.sm, marginBottom: spacing.md }}>
          {scope.exceptions.map((exc) => (
            <div key={exc.id} className="vulnasys-note-card">
              <div>{exc.description}</div>
              <div style={{ display: "flex", justifyContent: "space-between", marginTop: spacing.xs, fontSize: 12, color: colors.textMuted }}>
                <span>
                  {exc.created_by_username || "Unknown"} &middot; {new Date(exc.created_at).toLocaleString()}
                </span>
                {isElevated && (
                  <button onClick={() => handleRemoveException(exc)} style={rowActionButtonStyle}>
                    Remove
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
        {isElevated && (
          <form onSubmit={handleAddException} style={{ display: "flex", gap: spacing.sm }}>
            <input
              value={newException}
              onChange={(e) => setNewException(e.target.value)}
              placeholder="Describe the exception"
              style={{ ...inputStyle, flex: 1 }}
            />
            <button type="submit" disabled={busy} style={rowActionButtonStyle}>
              Add
            </button>
          </form>
        )}
      </Panel>
    </div>
  );
}

function AssetScopeTable({ assets, emptyText }) {
  if (!assets || assets.length === 0) {
    return <div style={{ color: colors.textMuted }}>{emptyText}</div>;
  }
  return (
    <div className="vulnasys-detail-table-wrap">
      <table className="vulnasys-detail-table">
        <thead>
          <tr>
            <th>Name</th>
            <th>Type</th>
            <th>Identifier</th>
          </tr>
        </thead>
        <tbody>
          {assets.map((a) => (
            <tr key={a.id}>
              <td>{a.name}</td>
              <td>{a.asset_type}</td>
              <td>{a.identifier}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/* ==================== TEAM TAB ==================== */

function TeamTab({ projectId, isElevated }) {
  const [members, setMembers] = useState(null);
  const [error, setError] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [userOptions, setUserOptions] = useState(null);
  const [pickedUserId, setPickedUserId] = useState("");
  const [pickedRole, setPickedRole] = useState("Tester");
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");

  const load = useCallback(() => {
    fetchTeam(projectId)
      .then((rows) => {
        setMembers(rows);
        setError(false);
      })
      .catch(() => setError(true));
  }, [projectId]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (!isElevated) return;
    getUsers()
      .then((res) => setUserOptions(res.data))
      .catch(() => setUserOptions(null));
  }, [isElevated]);

  async function handleAdd(e) {
    e.preventDefault();
    if (!pickedUserId) return;
    setSaving(true);
    setFormError("");
    try {
      await addTeamMember(projectId, { user_id: Number(pickedUserId), role_on_project: pickedRole });
      setPickedUserId("");
      setPickedRole("Tester");
      setShowForm(false);
      load();
    } catch (err) {
      setFormError(err?.response?.data?.detail || "Could not add team member.");
    } finally {
      setSaving(false);
    }
  }

  async function handleRoleChange(member, role) {
    await updateTeamMember(projectId, member.id, role);
    load();
  }

  async function handleRemove(member) {
    await removeTeamMember(projectId, member.id);
    load();
  }

  return (
    <div style={{ display: "grid", gap: spacing.lg }}>
      {isElevated && (
        <div>
          <button onClick={() => setShowForm((v) => !v)} style={primaryButtonStyle}>
            {showForm ? "Cancel" : "+ Add Team Member"}
          </button>
        </div>
      )}

      {showForm && isElevated && (
        <Panel title="Add Team Member">
          {userOptions ? (
            <form onSubmit={handleAdd} style={{ display: "grid", gap: spacing.sm, maxWidth: 420 }}>
              <label style={fieldLabelStyle}>User</label>
              <select value={pickedUserId} onChange={(e) => setPickedUserId(e.target.value)} style={inputStyle} required>
                <option value="">Select a user</option>
                {userOptions.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.username}
                  </option>
                ))}
              </select>
              <label style={fieldLabelStyle}>Role on Project</label>
              <select value={pickedRole} onChange={(e) => setPickedRole(e.target.value)} style={inputStyle}>
                {TEAM_ROLES.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
              {formError && <div style={{ color: colors.critical, fontSize: 13 }}>{formError}</div>}
              <button type="submit" disabled={saving} style={primaryButtonStyle}>
                {saving ? "Adding..." : "Add to Team"}
              </button>
            </form>
          ) : (
            <div style={{ color: colors.textMuted }}>
              The user directory is only available to Admin accounts today. Ask an Admin to add this
              team member.
            </div>
          )}
        </Panel>
      )}

      <Panel title="Team">
        {members === null && !error && <div style={{ color: colors.textMuted }}>Loading...</div>}
        {error && (
          <div>
            <div style={{ color: colors.textMuted, marginBottom: spacing.sm }}>Unable to load team.</div>
            <button onClick={load} style={retryButtonStyle}>
              Retry
            </button>
          </div>
        )}
        {members && members.length === 0 && <div style={{ color: colors.textMuted }}>No team members assigned yet.</div>}
        {members && members.length > 0 && (
          <div className="vulnasys-detail-table-wrap">
            <table className="vulnasys-detail-table">
              <thead>
                <tr>
                  <th>User</th>
                  <th>Role</th>
                  <th>Assigned Assets</th>
                  <th>Assigned Findings</th>
                  {isElevated && <th>Actions</th>}
                </tr>
              </thead>
              <tbody>
                {members.map((m) => (
                  <tr key={m.id}>
                    <td>{m.username || `User #${m.user_id}`}</td>
                    <td>
                      {isElevated ? (
                        <select value={m.role_on_project} onChange={(e) => handleRoleChange(m, e.target.value)} style={inputStyle}>
                          {TEAM_ROLES.map((r) => (
                            <option key={r} value={r}>
                              {r}
                            </option>
                          ))}
                        </select>
                      ) : (
                        m.role_on_project
                      )}
                    </td>
                    <td>{m.assigned_assets_count}</td>
                    <td>{m.assigned_findings_count}</td>
                    {isElevated && (
                      <td>
                        <button onClick={() => handleRemove(m)} style={rowActionButtonStyle}>
                          Remove
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
    </div>
  );
}

/* ==================== MILESTONES TAB ==================== */

function MilestonesTab({ projectId, isElevated }) {
  const [milestones, setMilestones] = useState(null);
  const [error, setError] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState("");
  const [phase, setPhase] = useState("Recon");
  const [dueDate, setDueDate] = useState("");
  const [saving, setSaving] = useState(false);

  const load = useCallback(() => {
    fetchMilestones(projectId)
      .then((rows) => {
        setMilestones(rows);
        setError(false);
      })
      .catch(() => setError(true));
  }, [projectId]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleAdd(e) {
    e.preventDefault();
    setSaving(true);
    try {
      await createMilestone(projectId, { title, phase, due_date: dueDate || null });
      setTitle("");
      setPhase("Recon");
      setDueDate("");
      setShowForm(false);
      load();
    } finally {
      setSaving(false);
    }
  }

  async function handleStatusChange(m, status) {
    await updateMilestone(projectId, m.id, { status });
    load();
  }

  async function handleDelete(m) {
    await deleteMilestone(projectId, m.id);
    load();
  }

  return (
    <div style={{ display: "grid", gap: spacing.lg }}>
      {isElevated && (
        <div>
          <button onClick={() => setShowForm((v) => !v)} style={primaryButtonStyle}>
            {showForm ? "Cancel" : "+ Add Milestone"}
          </button>
        </div>
      )}

      {showForm && isElevated && (
        <Panel title="Add Milestone">
          <form onSubmit={handleAdd} style={{ display: "grid", gap: spacing.sm, maxWidth: 420 }}>
            <label style={fieldLabelStyle}>Title *</label>
            <input value={title} onChange={(e) => setTitle(e.target.value)} style={inputStyle} required />
            <label style={fieldLabelStyle}>Phase</label>
            <select value={phase} onChange={(e) => setPhase(e.target.value)} style={inputStyle}>
              {MILESTONE_PHASES.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </select>
            <label style={fieldLabelStyle}>Due Date</label>
            <input type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} style={inputStyle} />
            <button type="submit" disabled={saving} style={primaryButtonStyle}>
              {saving ? "Adding..." : "Add Milestone"}
            </button>
          </form>
        </Panel>
      )}

      <Panel title="Timeline">
        {milestones === null && !error && <div style={{ color: colors.textMuted }}>Loading...</div>}
        {error && (
          <div>
            <div style={{ color: colors.textMuted, marginBottom: spacing.sm }}>Unable to load milestones.</div>
            <button onClick={load} style={retryButtonStyle}>
              Retry
            </button>
          </div>
        )}
        {milestones && milestones.length === 0 && <div style={{ color: colors.textMuted }}>No milestones yet.</div>}
        {milestones && milestones.length > 0 && (
          <div className="vulnasys-detail-table-wrap">
            <table className="vulnasys-detail-table">
              <thead>
                <tr>
                  <th>Title</th>
                  <th>Phase</th>
                  <th>Due Date</th>
                  <th>Status</th>
                  {isElevated && <th>Actions</th>}
                </tr>
              </thead>
              <tbody>
                {milestones.map((m) => (
                  <tr key={m.id}>
                    <td>{m.title}</td>
                    <td>{m.phase}</td>
                    <td>{m.due_date || "—"}</td>
                    <td>
                      {isElevated ? (
                        <select value={m.status} onChange={(e) => handleStatusChange(m, e.target.value)} style={inputStyle}>
                          {MILESTONE_STATUSES.map((s) => (
                            <option key={s} value={s}>
                              {s}
                            </option>
                          ))}
                        </select>
                      ) : (
                        m.status
                      )}
                    </td>
                    {isElevated && (
                      <td>
                        <button onClick={() => handleDelete(m)} style={rowActionButtonStyle}>
                          Delete
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
    </div>
  );
}

/* ==================== CHECKLIST TAB ==================== */

function ChecklistTab({ projectId, canEdit }) {
  const [items, setItems] = useState(null);
  const [coverage, setCoverage] = useState(null);
  const [error, setError] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [category, setCategory] = useState("");
  const [itemText, setItemText] = useState("");
  const [saving, setSaving] = useState(false);

  const load = useCallback(() => {
    Promise.all([fetchChecklist(projectId), fetchChecklistCoverage(projectId)])
      .then(([rows, cov]) => {
        setItems(rows);
        setCoverage(cov);
        setError(false);
      })
      .catch(() => setError(true));
  }, [projectId]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleAdd(e) {
    e.preventDefault();
    setSaving(true);
    try {
      await createChecklistItem(projectId, { category, item_text: itemText });
      setCategory("");
      setItemText("");
      setShowForm(false);
      load();
    } finally {
      setSaving(false);
    }
  }

  async function handleStatusChange(item, status) {
    await updateChecklistItem(projectId, item.id, { status });
    load();
  }

  async function handleDelete(item) {
    await deleteChecklistItem(projectId, item.id);
    load();
  }

  return (
    <div style={{ display: "grid", gap: spacing.lg }}>
      {coverage && (
        <div className="vulnasys-stats-grid">
          <StatCard label="Coverage" value={`${coverage.coverage_pct}%`} color={colors.gold} />
          <StatCard label="Items Done" value={`${coverage.done_items} / ${coverage.total_items}`} />
        </div>
      )}

      {canEdit && (
        <div>
          <button onClick={() => setShowForm((v) => !v)} style={primaryButtonStyle}>
            {showForm ? "Cancel" : "+ Add Checklist Item"}
          </button>
        </div>
      )}

      {showForm && canEdit && (
        <Panel title="Add Checklist Item">
          <form onSubmit={handleAdd} style={{ display: "grid", gap: spacing.sm, maxWidth: 420 }}>
            <label style={fieldLabelStyle}>Category *</label>
            <input value={category} onChange={(e) => setCategory(e.target.value)} style={inputStyle} required placeholder="e.g. Authentication Testing" />
            <label style={fieldLabelStyle}>Item *</label>
            <input value={itemText} onChange={(e) => setItemText(e.target.value)} style={inputStyle} required />
            <button type="submit" disabled={saving} style={primaryButtonStyle}>
              {saving ? "Adding..." : "Add Item"}
            </button>
          </form>
        </Panel>
      )}

      <Panel title="Methodology Checklist">
        {items === null && !error && <div style={{ color: colors.textMuted }}>Loading...</div>}
        {error && (
          <div>
            <div style={{ color: colors.textMuted, marginBottom: spacing.sm }}>Unable to load checklist.</div>
            <button onClick={load} style={retryButtonStyle}>
              Retry
            </button>
          </div>
        )}
        {items && items.length === 0 && <div style={{ color: colors.textMuted }}>No checklist items yet.</div>}
        {items && items.length > 0 && (
          <div className="vulnasys-detail-table-wrap">
            <table className="vulnasys-detail-table">
              <thead>
                <tr>
                  <th>Category</th>
                  <th>Item</th>
                  <th>Status</th>
                  {canEdit && <th>Actions</th>}
                </tr>
              </thead>
              <tbody>
                {items.map((it) => (
                  <tr key={it.id}>
                    <td>{it.category}</td>
                    <td>{it.item_text}</td>
                    <td>
                      {canEdit ? (
                        <select value={it.status} onChange={(e) => handleStatusChange(it, e.target.value)} style={inputStyle}>
                          {CHECKLIST_STATUSES.map((s) => (
                            <option key={s} value={s}>
                              {s}
                            </option>
                          ))}
                        </select>
                      ) : (
                        it.status
                      )}
                    </td>
                    {canEdit && (
                      <td>
                        <button onClick={() => handleDelete(it)} style={rowActionButtonStyle}>
                          Delete
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
    </div>
  );
}

/* ==================== COMMENTS TAB ==================== */

function CommentsTab({ projectId, currentUser }) {
  const [comments, setComments] = useState(null);
  const [error, setError] = useState(false);
  const [newBody, setNewBody] = useState("");
  const [saving, setSaving] = useState(false);
  const [replyTo, setReplyTo] = useState(null);
  const [replyBody, setReplyBody] = useState("");
  const [editingId, setEditingId] = useState(null);
  const [editBody, setEditBody] = useState("");

  const load = useCallback(() => {
    fetchComments(projectId)
      .then((rows) => {
        setComments(rows);
        setError(false);
      })
      .catch(() => setError(true));
  }, [projectId]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleAdd(e) {
    e.preventDefault();
    if (!newBody.trim()) return;
    setSaving(true);
    try {
      await createComment(projectId, { body: newBody.trim() });
      setNewBody("");
      load();
    } finally {
      setSaving(false);
    }
  }

  async function handleReply(parentId) {
    if (!replyBody.trim()) return;
    setSaving(true);
    try {
      await createComment(projectId, { body: replyBody.trim(), parent_comment_id: parentId });
      setReplyTo(null);
      setReplyBody("");
      load();
    } finally {
      setSaving(false);
    }
  }

  async function handleResolveToggle(comment) {
    if (comment.resolved_at) {
      await unresolveComment(projectId, comment.id);
    } else {
      await resolveComment(projectId, comment.id);
    }
    load();
  }

  async function handleSaveEdit(comment) {
    if (!editBody.trim()) return;
    await updateComment(projectId, comment.id, editBody.trim());
    setEditingId(null);
    load();
  }

  async function handleDelete(comment) {
    await deleteComment(projectId, comment.id);
    load();
  }

  const topLevel = comments ? comments.filter((c) => !c.parent_comment_id) : [];
  const repliesByParent = {};
  if (comments) {
    for (const c of comments) {
      if (c.parent_comment_id) {
        repliesByParent[c.parent_comment_id] = repliesByParent[c.parent_comment_id] || [];
        repliesByParent[c.parent_comment_id].push(c);
      }
    }
  }

  function canModify(comment) {
    return currentUser && (comment.created_by === currentUser.id || FULL_ACCESS_ROLES.includes(currentUser.role));
  }

  function renderComment(comment, isReply) {
    return (
      <div key={comment.id} className="vulnasys-note-card" style={isReply ? { marginLeft: 32 } : undefined}>
        {editingId === comment.id ? (
          <div style={{ display: "grid", gap: spacing.sm }}>
            <textarea value={editBody} onChange={(e) => setEditBody(e.target.value)} rows={2} style={{ ...inputStyle, resize: "vertical", fontFamily: "inherit" }} />
            <div style={{ display: "flex", gap: spacing.sm }}>
              <button onClick={() => handleSaveEdit(comment)} style={rowActionButtonStyle}>
                Save
              </button>
              <button onClick={() => setEditingId(null)} style={rowActionButtonStyle}>
                Cancel
              </button>
            </div>
          </div>
        ) : (
          <>
            <div style={{ whiteSpace: "pre-wrap" }}>{comment.body}</div>
            <div style={{ display: "flex", justifyContent: "space-between", marginTop: spacing.sm, fontSize: 12, color: colors.textMuted, flexWrap: "wrap", gap: spacing.xs }}>
              <span>
                {comment.created_by_username || "Unknown"} &middot; {new Date(comment.created_at).toLocaleString()}
                {comment.resolved_at && <span style={{ color: colors.low }}> &middot; Resolved</span>}
                {comment.is_client_visible && <span style={{ color: colors.info }}> &middot; Client-visible</span>}
              </span>
              <span style={{ display: "flex", gap: spacing.xs }}>
                {!isReply && (
                  <button onClick={() => setReplyTo(replyTo === comment.id ? null : comment.id)} style={rowActionButtonStyle}>
                    Reply
                  </button>
                )}
                <button onClick={() => handleResolveToggle(comment)} style={rowActionButtonStyle}>
                  {comment.resolved_at ? "Unresolve" : "Resolve"}
                </button>
                {canModify(comment) && (
                  <>
                    <button
                      onClick={() => {
                        setEditingId(comment.id);
                        setEditBody(comment.body);
                      }}
                      style={rowActionButtonStyle}
                    >
                      Edit
                    </button>
                    <button onClick={() => handleDelete(comment)} style={rowActionButtonStyle}>
                      Delete
                    </button>
                  </>
                )}
              </span>
            </div>
            {replyTo === comment.id && (
              <div style={{ display: "flex", gap: spacing.sm, marginTop: spacing.sm }}>
                <input
                  value={replyBody}
                  onChange={(e) => setReplyBody(e.target.value)}
                  placeholder="Write a reply..."
                  style={{ ...inputStyle, flex: 1 }}
                />
                <button onClick={() => handleReply(comment.id)} disabled={saving} style={rowActionButtonStyle}>
                  Send
                </button>
              </div>
            )}
          </>
        )}
      </div>
    );
  }

  return (
    <div style={{ display: "grid", gap: spacing.lg }}>
      <Panel title="New Comment">
        <form onSubmit={handleAdd} style={{ display: "grid", gap: spacing.sm }}>
          <textarea
            value={newBody}
            onChange={(e) => setNewBody(e.target.value)}
            rows={3}
            style={{ ...inputStyle, resize: "vertical", fontFamily: "inherit" }}
            placeholder="Start a new discussion thread..."
          />
          <div>
            <button type="submit" disabled={saving} style={primaryButtonStyle}>
              {saving ? "Posting..." : "Post Comment"}
            </button>
          </div>
        </form>
      </Panel>

      <Panel title="Discussion">
        {comments === null && !error && <div style={{ color: colors.textMuted }}>Loading...</div>}
        {error && (
          <div>
            <div style={{ color: colors.textMuted, marginBottom: spacing.sm }}>Unable to load comments.</div>
            <button onClick={load} style={retryButtonStyle}>
              Retry
            </button>
          </div>
        )}
        {comments && comments.length === 0 && <div style={{ color: colors.textMuted }}>No comments yet.</div>}
        {comments && comments.length > 0 && (
          <div style={{ display: "grid", gap: spacing.md }}>
            {topLevel.map((c) => (
              <div key={c.id} style={{ display: "grid", gap: spacing.sm }}>
                {renderComment(c, false)}
                {(repliesByParent[c.id] || []).map((r) => renderComment(r, true))}
              </div>
            ))}
          </div>
        )}
      </Panel>
    </div>
  );
}

/* ==================== CLOSURE & SETTINGS TAB ==================== */

function ClosureTab({ project, isElevated, onChanged }) {
  const [readiness, setReadiness] = useState(null);
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState(false);
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState("");

  const load = useCallback(() => {
    Promise.all([fetchClosureReadiness(project.id), fetchClosureSummary(project.id)])
      .then(([r, s]) => {
        setReadiness(r);
        setSummary(s);
        setError(false);
      })
      .catch(() => setError(true));
  }, [project.id]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleClose() {
    setBusy(true);
    setActionError("");
    try {
      await closeProject(project.id);
      onChanged();
      load();
    } catch (err) {
      const detail = err?.response?.data?.detail;
      setActionError(typeof detail === "string" ? detail : detail?.message || "Could not close project.");
    } finally {
      setBusy(false);
    }
  }

  async function handleReopen() {
    setBusy(true);
    try {
      await reopenProject(project.id);
      onChanged();
      load();
    } finally {
      setBusy(false);
    }
  }

  async function handleSignoff() {
    setBusy(true);
    try {
      await recordSignoff(project.id, "Signed off via workspace");
      load();
    } finally {
      setBusy(false);
    }
  }

  if (error) {
    return (
      <Panel title="Closure & Settings">
        <div style={{ color: colors.textMuted, marginBottom: spacing.sm }}>Unable to load closure data.</div>
        <button onClick={load} style={retryButtonStyle}>
          Retry
        </button>
      </Panel>
    );
  }

  return (
    <div style={{ display: "grid", gap: spacing.lg }}>
      <Panel title="Closure Readiness">
        {!readiness ? (
          <div style={{ color: colors.textMuted }}>Loading...</div>
        ) : (
          <>
            <div
              style={{
                display: "inline-block",
                marginBottom: spacing.md,
                padding: "4px 12px",
                borderRadius: radius.sm,
                fontSize: 13,
                fontWeight: 600,
                color: readiness.ready ? colors.low : colors.critical,
                border: `1px solid ${readiness.ready ? colors.low : colors.critical}`,
              }}
            >
              {readiness.ready ? "Ready to close" : "Not ready to close"}
            </div>
            {readiness.blockers.length > 0 && (
              <ul style={{ margin: 0, paddingLeft: 20, color: colors.textMuted }}>
                {readiness.blockers.map((b, i) => (
                  <li key={i}>{b}</li>
                ))}
              </ul>
            )}
            <dl className="vulnasys-detail-list" style={{ marginTop: spacing.md }}>
              <dt>Open Critical Findings</dt>
              <dd>{readiness.open_critical_findings}</dd>
              <dt>Open High Findings</dt>
              <dd>{readiness.open_high_findings}</dd>
              <dt>Checklist Coverage</dt>
              <dd>{readiness.checklist_coverage_pct}%</dd>
              <dt>Scope Locked</dt>
              <dd>{readiness.scope_locked ? "Yes" : "No"}</dd>
              <dt>Client Sign-off Captured</dt>
              <dd>{readiness.client_signoff_captured ? "Yes" : "No"}</dd>
            </dl>

            {isElevated && (
              <div style={{ display: "flex", gap: spacing.sm, marginTop: spacing.md, flexWrap: "wrap" }}>
                {project.status !== "Closed" ? (
                  <button onClick={handleClose} disabled={busy} style={primaryButtonStyle}>
                    {busy ? "Closing..." : "Close Project"}
                  </button>
                ) : (
                  <button onClick={handleReopen} disabled={busy} style={rowActionButtonStyle}>
                    Reopen Project
                  </button>
                )}
                {!readiness.client_signoff_captured && (
                  <button onClick={handleSignoff} disabled={busy} style={rowActionButtonStyle}>
                    Record Client Sign-off
                  </button>
                )}
              </div>
            )}
            {actionError && <div style={{ color: colors.critical, fontSize: 13, marginTop: spacing.sm }}>{actionError}</div>}
          </>
        )}
      </Panel>

      <Panel title="Closure Summary">
        {!summary ? (
          <div style={{ color: colors.textMuted }}>Loading...</div>
        ) : (
          <dl className="vulnasys-detail-list">
            <dt>Status</dt>
            <dd>{summary.status}</dd>
            <dt>Closed At</dt>
            <dd>{summary.closed_at ? new Date(summary.closed_at).toLocaleString() : "—"}</dd>
            <dt>Duration</dt>
            <dd>{summary.duration_days !== null ? `${summary.duration_days} days` : "—"}</dd>
            <dt>Team Size</dt>
            <dd>{summary.team_size}</dd>
            <dt>Milestones</dt>
            <dd>{summary.milestone_count}</dd>
            <dt>Checklist Coverage</dt>
            <dd>{summary.checklist_coverage_pct}%</dd>
            <dt>Findings by Severity</dt>
            <dd>
              {Object.keys(summary.findings_by_severity).length === 0
                ? "—"
                : Object.entries(summary.findings_by_severity)
                    .map(([sev, count]) => `${sev}: ${count}`)
                    .join(", ")}
            </dd>
          </dl>
        )}
      </Panel>
    </div>
  );
}

/* ==================== SHARED SUBCOMPONENTS ==================== */

function StatusBadge({ status, archived }) {
  const label = archived ? "Archived (deleted)" : status;
  const color = archived ? colors.textMuted : STATUS_COLOR[status] || colors.textMuted;
  return (
    <span
      style={{
        display: "inline-block",
        padding: "2px 10px",
        borderRadius: radius.sm,
        fontSize: 12,
        fontWeight: 600,
        color,
        border: `1px solid ${color}`,
      }}
    >
      {label}
    </span>
  );
}

function StatCard({ label, value, color }) {
  return (
    <Panel>
      <div style={{ color: colors.textMuted, fontSize: 12 }}>{label}</div>
      <div style={{ fontSize: 26, fontWeight: 700, color: color || colors.text }}>{value}</div>
    </Panel>
  );
}

/* ==================== STYLES ==================== */

const inputStyle = {
  background: colors.panel,
  border: `1px solid ${colors.border}`,
  borderRadius: radius.sm,
  color: colors.text,
  padding: "6px 10px",
  fontSize: 13,
};

const fieldLabelStyle = {
  fontSize: 12,
  color: colors.textMuted,
  marginBottom: -6,
};

const primaryButtonStyle = {
  background: "transparent",
  border: `1px solid ${colors.goldSoft}`,
  color: colors.gold,
  borderRadius: radius.sm,
  padding: "8px 16px",
  fontSize: 13,
  fontWeight: 600,
  cursor: "pointer",
};

const dangerButtonStyle = {
  ...primaryButtonStyle,
  border: `1px solid rgba(255,77,79,0.4)`,
  color: colors.critical,
};

const retryButtonStyle = { ...primaryButtonStyle, padding: "6px 14px" };

const rowActionButtonStyle = {
  background: "transparent",
  border: `1px solid ${colors.border}`,
  color: colors.textMuted,
  borderRadius: radius.sm,
  padding: "4px 10px",
  fontSize: 12,
  cursor: "pointer",
};

/* ==================== RESPONSIVE STYLES ==================== */

function DetailStyles() {
  return (
    <style>{`
      .vulnasys-detail-tabs {
        display: flex;
        gap: ${spacing.sm}px;
        border-bottom: 1px solid ${colors.border};
        flex-wrap: wrap;
      }
      .vulnasys-tab {
        background: transparent;
        border: none;
        color: ${colors.textMuted};
        padding: 8px 4px;
        margin-right: ${spacing.md}px;
        font-size: 13px;
        cursor: pointer;
        border-bottom: 2px solid transparent;
      }
      .vulnasys-tab.active {
        color: ${colors.gold};
        border-bottom-color: ${colors.gold};
      }
      .vulnasys-detail-table-wrap {
        overflow-x: auto;
      }
      .vulnasys-detail-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
      }
      .vulnasys-detail-table th {
        text-align: left;
        color: ${colors.textMuted};
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 0.4px;
        padding: 8px 10px;
        border-bottom: 1px solid ${colors.border};
        white-space: nowrap;
      }
      .vulnasys-detail-table td {
        padding: 10px;
        border-bottom: 1px solid ${colors.border};
        vertical-align: middle;
      }
      .vulnasys-note-card {
        border: 1px solid ${colors.border};
        border-radius: ${radius.sm}px;
        padding: ${spacing.md}px;
        background: rgba(255,255,255,0.02);
      }
      .vulnasys-detail-list {
        display: grid;
        grid-template-columns: 180px 1fr;
        row-gap: ${spacing.sm}px;
        column-gap: ${spacing.md}px;
        margin: 0;
      }
      .vulnasys-stats-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: ${spacing.md}px;
      }
      .vulnasys-at-risk-badge {
        display: inline-block;
        margin-left: 10px;
        padding: 2px 10px;
        border-radius: 999px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.3px;
        text-transform: uppercase;
        color: ${colors.critical};
        border: 1px solid ${colors.critical};
        vertical-align: middle;
      }

      @media (max-width: 900px) {
        .vulnasys-stats-grid {
          grid-template-columns: repeat(2, 1fr);
        }
      }

      @media (max-width: 660px) {
        .vulnasys-stats-grid {
          grid-template-columns: 1fr;
        }
        .vulnasys-detail-list {
          grid-template-columns: 1fr;
        }
      }
    `}</style>
  );
}
