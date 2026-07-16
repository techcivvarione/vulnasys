import { useEffect, useState, useCallback } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import DashboardLayout from "../layouts/DashboardLayout";
import Panel from "../components/Panel";
import { colors, spacing, radius } from "../theme/tokens";
import {
  fetchClient,
  updateClient,
  archiveClient,
  restoreClient,
  fetchContacts,
  createContact,
  updateContact,
  deleteContact,
  fetchNotes,
  createNote,
  updateNote,
  deleteNote,
  fetchTags,
  addTag,
  removeTag,
  fetchActivity,
  fetchLinkedProjects,
} from "../api/clients";
import { getUsers } from "../api/users";

const FULL_ACCESS_ROLES = ["Admin", "Team Lead", "Project Manager"];
const STATUSES = ["Active", "Prospect", "Archived"];
const ROLE_TYPES = ["technical", "billing", "executive"];

const STATUS_COLOR = {
  Active: colors.low,
  Prospect: colors.info,
  Archived: colors.textMuted,
};

const TABS = [
  { key: "overview", label: "Overview" },
  { key: "contacts", label: "Contacts" },
  { key: "notes", label: "Notes" },
  { key: "activity", label: "Activity" },
  { key: "projects", label: "Projects" },
];

export default function ClientDetail({ user, setUser }) {
  const { clientId } = useParams();
  const navigate = useNavigate();
  const isElevated = FULL_ACCESS_ROLES.includes(user?.role);

  const [client, setClient] = useState(null);
  const [error, setError] = useState(false);
  const [notFound, setNotFound] = useState(false);
  const [tab, setTab] = useState("overview");

  const loadClient = useCallback(() => {
    setError(false);
    setNotFound(false);
    fetchClient(clientId)
      .then(setClient)
      .catch((err) => {
        if (err?.response?.status === 404) setNotFound(true);
        else setError(true);
      });
  }, [clientId]);

  useEffect(() => {
    setClient(null);
    loadClient();
  }, [loadClient]);

  if (notFound) {
    return (
      <DashboardLayout user={user} setUser={setUser}>
        <Panel title="Client Not Found">
          <div style={{ color: colors.textMuted, marginBottom: spacing.md }}>
            This client does not exist or you do not have access to it.
          </div>
          <Link to="/clients" style={{ color: colors.gold }}>
            &larr; Back to Clients
          </Link>
        </Panel>
      </DashboardLayout>
    );
  }

  if (error) {
    return (
      <DashboardLayout user={user} setUser={setUser}>
        <Panel title="Client">
          <div style={{ color: colors.textMuted, marginBottom: spacing.md }}>
            Unable to load this client. This may be a temporary network or server issue.
          </div>
          <button onClick={loadClient} style={primaryButtonStyle}>
            Retry
          </button>
        </Panel>
      </DashboardLayout>
    );
  }

  if (!client) {
    return (
      <DashboardLayout user={user} setUser={setUser}>
        <Panel title="Client">
          <div style={{ color: colors.textMuted }}>Loading...</div>
        </Panel>
      </DashboardLayout>
    );
  }

  return (
    <DashboardLayout user={user} setUser={setUser}>
      <DetailStyles />

      <div style={{ marginBottom: spacing.sm }}>
        <Link to="/clients" style={{ color: colors.textMuted, fontSize: 13 }}>
          &larr; Back to Clients
        </Link>
      </div>

      <ClientHeader
        client={client}
        isElevated={isElevated}
        onChanged={loadClient}
      />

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
        <OverviewTab client={client} isElevated={isElevated} onChanged={loadClient} />
      )}
      {tab === "contacts" && <ContactsTab clientId={client.id} isElevated={isElevated} />}
      {tab === "notes" && <NotesTab clientId={client.id} isElevated={isElevated} />}
      {tab === "activity" && <ActivityTab clientId={client.id} />}
      {tab === "projects" && <ProjectsTab clientId={client.id} />}
    </DashboardLayout>
  );
}

/* ==================== HEADER ==================== */

function ClientHeader({ client, isElevated, onChanged }) {
  const [busy, setBusy] = useState(false);

  async function handleArchive() {
    setBusy(true);
    try {
      await archiveClient(client.id);
      onChanged();
    } finally {
      setBusy(false);
    }
  }

  async function handleRestore() {
    setBusy(true);
    try {
      await restoreClient(client.id);
      onChanged();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div
      style={{
        display: "flex",
        justifyContent: "space-between",
        alignItems: "flex-start",
        flexWrap: "wrap",
        gap: spacing.md,
      }}
    >
      <div>
        <h1 style={{ margin: 0 }}>{client.name}</h1>
        <div style={{ display: "flex", gap: spacing.sm, alignItems: "center", marginTop: spacing.xs }}>
          <StatusBadge status={client.status} archived={!!client.deleted_at} />
          {client.industry && (
            <span style={{ color: colors.textMuted, fontSize: 13 }}>{client.industry}</span>
          )}
          {client.account_owner_username && (
            <span style={{ color: colors.textMuted, fontSize: 13 }}>
              Owner: {client.account_owner_username}
            </span>
          )}
        </div>
      </div>

      {isElevated && (
        <div style={{ display: "flex", gap: spacing.sm }}>
          {client.deleted_at ? (
            <button onClick={handleRestore} disabled={busy} style={primaryButtonStyle}>
              {busy ? "Restoring..." : "Restore"}
            </button>
          ) : (
            <button onClick={handleArchive} disabled={busy} style={dangerButtonStyle}>
              {busy ? "Archiving..." : "Archive"}
            </button>
          )}
        </div>
      )}
    </div>
  );
}

/* ==================== OVERVIEW TAB ==================== */

function OverviewTab({ client, isElevated, onChanged }) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(client.name);
  const [industry, setIndustry] = useState(client.industry || "");
  const [status, setStatus] = useState(client.status);
  const [accountOwnerId, setAccountOwnerId] = useState(client.account_owner_id || "");
  const [ownerOptions, setOwnerOptions] = useState(null);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");

  const [tags, setTags] = useState(client.tags || []);
  const [tagRows, setTagRows] = useState(null); // full {id, tag} rows for deletion
  const [newTag, setNewTag] = useState("");
  const [tagBusy, setTagBusy] = useState(false);

  useEffect(() => {
    if (!isElevated) return;
    getUsers()
      .then((res) => setOwnerOptions(res.data))
      .catch(() => setOwnerOptions(null));
  }, [isElevated]);

  useEffect(() => {
    fetchTags(client.id)
      .then((rows) => {
        setTagRows(rows);
        setTags(rows.map((r) => r.tag));
      })
      .catch(() => setTagRows(null));
  }, [client.id]);

  function startEdit() {
    setName(client.name);
    setIndustry(client.industry || "");
    setStatus(client.status);
    setAccountOwnerId(client.account_owner_id || "");
    setFormError("");
    setEditing(true);
  }

  async function handleSave(e) {
    e.preventDefault();
    setSaving(true);
    setFormError("");
    try {
      await updateClient(client.id, {
        name,
        industry: industry || null,
        status,
        account_owner_id: accountOwnerId ? Number(accountOwnerId) : null,
      });
      setEditing(false);
      onChanged();
    } catch (err) {
      setFormError(err?.response?.data?.detail || "Could not update client.");
    } finally {
      setSaving(false);
    }
  }

  async function handleAddTag(e) {
    e.preventDefault();
    if (!newTag.trim()) return;
    setTagBusy(true);
    try {
      // add_tag returns a single ClientTagOut (idempotent: existing tag if
      // already present), so re-fetch the full list to stay authoritative.
      await addTag(client.id, newTag.trim());
      const rows = await fetchTags(client.id);
      setTagRows(rows);
      setTags(rows.map((r) => r.tag));
      setNewTag("");
    } finally {
      setTagBusy(false);
    }
  }

  async function handleRemoveTag(tagRow) {
    setTagBusy(true);
    try {
      await removeTag(client.id, tagRow.id);
      const rows = tagRows.filter((r) => r.id !== tagRow.id);
      setTagRows(rows);
      setTags(rows.map((r) => r.tag));
    } finally {
      setTagBusy(false);
    }
  }

  return (
    <div style={{ display: "grid", gap: spacing.lg }}>
      <Panel title="Details">
        {!editing ? (
          <>
            <dl style={detailListStyle}>
              <dt>Name</dt>
              <dd>{client.name}</dd>
              <dt>Industry</dt>
              <dd>{client.industry || "—"}</dd>
              <dt>Status</dt>
              <dd>
                <StatusBadge status={client.status} archived={!!client.deleted_at} />
              </dd>
              <dt>Account Owner</dt>
              <dd>{client.account_owner_username || "Unassigned"}</dd>
              <dt>Created</dt>
              <dd>{new Date(client.created_at).toLocaleString()}</dd>
              <dt>Last Updated</dt>
              <dd>{new Date(client.updated_at).toLocaleString()}</dd>
            </dl>
            {isElevated && !client.deleted_at && (
              <button onClick={startEdit} style={{ ...primaryButtonStyle, marginTop: spacing.md }}>
                Edit
              </button>
            )}
          </>
        ) : (
          <form onSubmit={handleSave} style={{ display: "grid", gap: spacing.sm, maxWidth: 480 }}>
            <label style={fieldLabelStyle} htmlFor="edit-name">
              Name *
            </label>
            <input
              id="edit-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              style={inputStyle}
              required
            />
            <label style={fieldLabelStyle} htmlFor="edit-industry">
              Industry
            </label>
            <input
              id="edit-industry"
              value={industry}
              onChange={(e) => setIndustry(e.target.value)}
              style={inputStyle}
            />
            <label style={fieldLabelStyle} htmlFor="edit-status">
              Status
            </label>
            <select id="edit-status" value={status} onChange={(e) => setStatus(e.target.value)} style={inputStyle}>
              {STATUSES.filter((s) => s !== "Archived").map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            {ownerOptions && (
              <>
                <label style={fieldLabelStyle} htmlFor="edit-owner">
                  Account Owner
                </label>
                <select
                  id="edit-owner"
                  value={accountOwnerId}
                  onChange={(e) => setAccountOwnerId(e.target.value)}
                  style={inputStyle}
                >
                  <option value="">Unassigned</option>
                  {ownerOptions.map((u) => (
                    <option key={u.id} value={u.id}>
                      {u.username}
                    </option>
                  ))}
                </select>
              </>
            )}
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

      <Panel title="Tags">
        <div style={{ display: "flex", gap: spacing.sm, flexWrap: "wrap", marginBottom: spacing.md }}>
          {tags.length === 0 && <span style={{ color: colors.textMuted }}>No tags yet.</span>}
          {tagRows &&
            tagRows.map((row) => (
              <span key={row.id} className="vulnasys-tag-chip">
                {row.tag}
                {isElevated && !client.deleted_at && (
                  <button
                    onClick={() => handleRemoveTag(row)}
                    disabled={tagBusy}
                    aria-label={`Remove tag ${row.tag}`}
                    className="vulnasys-tag-remove"
                  >
                    ×
                  </button>
                )}
              </span>
            ))}
        </div>
        {isElevated && !client.deleted_at && (
          <form onSubmit={handleAddTag} style={{ display: "flex", gap: spacing.sm }}>
            <label htmlFor="new-tag" style={visuallyHidden}>
              Add tag
            </label>
            <input
              id="new-tag"
              value={newTag}
              onChange={(e) => setNewTag(e.target.value)}
              placeholder="Add tag"
              style={inputStyle}
            />
            <button type="submit" disabled={tagBusy} style={rowActionButtonStyle}>
              Add
            </button>
          </form>
        )}
      </Panel>
    </div>
  );
}

/* ==================== CONTACTS TAB ==================== */

function ContactsTab({ clientId, isElevated }) {
  const [contacts, setContacts] = useState(null);
  const [error, setError] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [formName, setFormName] = useState("");
  const [formEmail, setFormEmail] = useState("");
  const [formPhone, setFormPhone] = useState("");
  const [formRole, setFormRole] = useState("technical");
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");

  const load = useCallback(() => {
    fetchContacts(clientId)
      .then((rows) => {
        setContacts(rows);
        setError(false);
      })
      .catch(() => setError(true));
  }, [clientId]);

  useEffect(() => {
    load();
  }, [load]);

  function resetForm() {
    setFormName("");
    setFormEmail("");
    setFormPhone("");
    setFormRole("technical");
    setFormError("");
    setEditingId(null);
  }

  function startEdit(c) {
    setEditingId(c.id);
    setFormName(c.name);
    setFormEmail(c.email || "");
    setFormPhone(c.phone || "");
    setFormRole(c.role_type || "technical");
    setShowForm(true);
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    setFormError("");
    const payload = {
      name: formName,
      email: formEmail || null,
      phone: formPhone || null,
      role_type: formRole,
    };
    try {
      if (editingId) {
        await updateContact(clientId, editingId, payload);
      } else {
        await createContact(clientId, payload);
      }
      resetForm();
      setShowForm(false);
      load();
    } catch (err) {
      setFormError(err?.response?.data?.detail || "Could not save contact.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(c) {
    await deleteContact(clientId, c.id);
    load();
  }

  return (
    <div style={{ display: "grid", gap: spacing.lg }}>
      {isElevated && (
        <div>
          <button
            onClick={() => {
              resetForm();
              setShowForm((v) => !v);
            }}
            style={primaryButtonStyle}
          >
            {showForm ? "Cancel" : "+ Add Contact"}
          </button>
        </div>
      )}

      {showForm && isElevated && (
        <Panel title={editingId ? "Edit Contact" : "New Contact"}>
          <form onSubmit={handleSubmit} style={{ display: "grid", gap: spacing.sm, maxWidth: 420 }}>
            <label style={fieldLabelStyle} htmlFor="contact-name">
              Name *
            </label>
            <input
              id="contact-name"
              value={formName}
              onChange={(e) => setFormName(e.target.value)}
              style={inputStyle}
              required
            />
            <label style={fieldLabelStyle} htmlFor="contact-email">
              Email
            </label>
            <input
              id="contact-email"
              type="email"
              value={formEmail}
              onChange={(e) => setFormEmail(e.target.value)}
              style={inputStyle}
            />
            <label style={fieldLabelStyle} htmlFor="contact-phone">
              Phone
            </label>
            <input
              id="contact-phone"
              value={formPhone}
              onChange={(e) => setFormPhone(e.target.value)}
              style={inputStyle}
            />
            <label style={fieldLabelStyle} htmlFor="contact-role">
              Role Type
            </label>
            <select id="contact-role" value={formRole} onChange={(e) => setFormRole(e.target.value)} style={inputStyle}>
              {ROLE_TYPES.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
            {formError && <div style={{ color: colors.critical, fontSize: 13 }}>{formError}</div>}
            <button type="submit" disabled={saving} style={primaryButtonStyle}>
              {saving ? "Saving..." : "Save Contact"}
            </button>
          </form>
        </Panel>
      )}

      <Panel title="Contacts">
        {contacts === null && !error && <div style={{ color: colors.textMuted }}>Loading...</div>}
        {error && (
          <div>
            <div style={{ color: colors.textMuted, marginBottom: spacing.sm }}>Unable to load contacts.</div>
            <button onClick={load} style={retryButtonStyle}>
              Retry
            </button>
          </div>
        )}
        {contacts && contacts.length === 0 && (
          <div style={{ color: colors.textMuted }}>No contacts yet.</div>
        )}
        {contacts && contacts.length > 0 && (
          <div className="vulnasys-detail-table-wrap">
            <table className="vulnasys-detail-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Phone</th>
                  <th>Role</th>
                  {isElevated && <th>Actions</th>}
                </tr>
              </thead>
              <tbody>
                {contacts.map((c) => (
                  <tr key={c.id}>
                    <td>{c.name}</td>
                    <td>{c.email || "—"}</td>
                    <td>{c.phone || "—"}</td>
                    <td>{c.role_type}</td>
                    {isElevated && (
                      <td style={{ display: "flex", gap: spacing.xs }}>
                        <button onClick={() => startEdit(c)} style={rowActionButtonStyle}>
                          Edit
                        </button>
                        <button onClick={() => handleDelete(c)} style={rowActionButtonStyle}>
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

/* ==================== NOTES TAB ==================== */

function NotesTab({ clientId, isElevated }) {
  const [notes, setNotes] = useState(null);
  const [error, setError] = useState(false);
  const [newBody, setNewBody] = useState("");
  const [saving, setSaving] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [editBody, setEditBody] = useState("");

  const load = useCallback(() => {
    fetchNotes(clientId)
      .then((rows) => {
        setNotes(rows);
        setError(false);
      })
      .catch(() => setError(true));
  }, [clientId]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleAdd(e) {
    e.preventDefault();
    if (!newBody.trim()) return;
    setSaving(true);
    try {
      await createNote(clientId, newBody.trim());
      setNewBody("");
      load();
    } finally {
      setSaving(false);
    }
  }

  function startEdit(n) {
    setEditingId(n.id);
    setEditBody(n.body);
  }

  async function handleSaveEdit(e) {
    e.preventDefault();
    if (!editBody.trim()) return;
    setSaving(true);
    try {
      await updateNote(clientId, editingId, editBody.trim());
      setEditingId(null);
      load();
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(n) {
    await deleteNote(clientId, n.id);
    load();
  }

  return (
    <div style={{ display: "grid", gap: spacing.lg }}>
      {isElevated && (
        <Panel title="Add Note">
          <form onSubmit={handleAdd} style={{ display: "grid", gap: spacing.sm }}>
            <label htmlFor="new-note" style={visuallyHidden}>
              New note
            </label>
            <textarea
              id="new-note"
              value={newBody}
              onChange={(e) => setNewBody(e.target.value)}
              rows={3}
              style={{ ...inputStyle, resize: "vertical", fontFamily: "inherit" }}
              placeholder="Add a note about this client..."
            />
            <div>
              <button type="submit" disabled={saving} style={primaryButtonStyle}>
                {saving ? "Saving..." : "Add Note"}
              </button>
            </div>
          </form>
        </Panel>
      )}

      <Panel title="Notes">
        {notes === null && !error && <div style={{ color: colors.textMuted }}>Loading...</div>}
        {error && (
          <div>
            <div style={{ color: colors.textMuted, marginBottom: spacing.sm }}>Unable to load notes.</div>
            <button onClick={load} style={retryButtonStyle}>
              Retry
            </button>
          </div>
        )}
        {notes && notes.length === 0 && <div style={{ color: colors.textMuted }}>No notes yet.</div>}
        {notes && notes.length > 0 && (
          <div style={{ display: "grid", gap: spacing.md }}>
            {notes.map((n) => (
              <div key={n.id} className="vulnasys-note-card">
                {editingId === n.id ? (
                  <form onSubmit={handleSaveEdit} style={{ display: "grid", gap: spacing.sm }}>
                    <textarea
                      value={editBody}
                      onChange={(e) => setEditBody(e.target.value)}
                      rows={3}
                      style={{ ...inputStyle, resize: "vertical", fontFamily: "inherit" }}
                    />
                    <div style={{ display: "flex", gap: spacing.sm }}>
                      <button type="submit" disabled={saving} style={rowActionButtonStyle}>
                        Save
                      </button>
                      <button type="button" onClick={() => setEditingId(null)} style={rowActionButtonStyle}>
                        Cancel
                      </button>
                    </div>
                  </form>
                ) : (
                  <>
                    <div style={{ whiteSpace: "pre-wrap" }}>{n.body}</div>
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        marginTop: spacing.sm,
                        fontSize: 12,
                        color: colors.textMuted,
                      }}
                    >
                      <span>
                        {n.created_by_username || "Unknown"} &middot;{" "}
                        {new Date(n.created_at).toLocaleString()}
                      </span>
                      {isElevated && (
                        <span style={{ display: "flex", gap: spacing.xs }}>
                          <button onClick={() => startEdit(n)} style={rowActionButtonStyle}>
                            Edit
                          </button>
                          <button onClick={() => handleDelete(n)} style={rowActionButtonStyle}>
                            Delete
                          </button>
                        </span>
                      )}
                    </div>
                  </>
                )}
              </div>
            ))}
          </div>
        )}
      </Panel>
    </div>
  );
}

/* ==================== ACTIVITY TAB ==================== */

function ActivityTab({ clientId }) {
  const [events, setEvents] = useState(null);
  const [error, setError] = useState(false);

  const load = useCallback(() => {
    fetchActivity(clientId)
      .then((rows) => {
        setEvents(rows);
        setError(false);
      })
      .catch(() => setError(true));
  }, [clientId]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <Panel title="Activity Timeline">
      {events === null && !error && <div style={{ color: colors.textMuted }}>Loading...</div>}
      {error && (
        <div>
          <div style={{ color: colors.textMuted, marginBottom: spacing.sm }}>Unable to load activity.</div>
          <button onClick={load} style={retryButtonStyle}>
            Retry
          </button>
        </div>
      )}
      {events && events.length === 0 && (
        <div style={{ color: colors.textMuted }}>No activity recorded yet.</div>
      )}
      {events && events.length > 0 && (
        <div style={{ display: "grid", gap: spacing.sm }}>
          {events.map((ev) => (
            <div key={ev.id} className="vulnasys-activity-row">
              <span style={{ color: colors.gold, fontWeight: 600 }}>{ev.action}</span>
              <span style={{ color: colors.textMuted }}>
                {" "}
                by {ev.actor_username || "Unknown"} &middot; {new Date(ev.created_at).toLocaleString()}
              </span>
            </div>
          ))}
        </div>
      )}
    </Panel>
  );
}

/* ==================== PROJECTS TAB ==================== */

function ProjectsTab({ clientId }) {
  const [projects, setProjects] = useState(null);
  const [error, setError] = useState(false);

  const load = useCallback(() => {
    fetchLinkedProjects(clientId)
      .then((rows) => {
        setProjects(rows);
        setError(false);
      })
      .catch(() => setError(true));
  }, [clientId]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <Panel title="Linked Projects">
      {projects === null && !error && <div style={{ color: colors.textMuted }}>Loading...</div>}
      {error && (
        <div>
          <div style={{ color: colors.textMuted, marginBottom: spacing.sm }}>Unable to load projects.</div>
          <button onClick={load} style={retryButtonStyle}>
            Retry
          </button>
        </div>
      )}
      {projects && projects.length === 0 && (
        <div style={{ color: colors.textMuted }}>
          No projects linked to this client yet. Engagements and Projects will be attachable here in a
          future module.
        </div>
      )}
      {projects && projects.length > 0 && (
        <div className="vulnasys-detail-table-wrap">
          <table className="vulnasys-detail-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Environment</th>
                <th>Status</th>
                <th>Start Date</th>
              </tr>
            </thead>
            <tbody>
              {projects.map((p) => (
                <tr key={p.id}>
                  <td>{p.name}</td>
                  <td>{p.environment}</td>
                  <td>{p.status}</td>
                  <td>{p.start_date}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Panel>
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

const detailListStyle = {
  display: "grid",
  gridTemplateColumns: "160px 1fr",
  rowGap: spacing.sm,
  columnGap: spacing.md,
  margin: 0,
};

const visuallyHidden = {
  position: "absolute",
  width: 1,
  height: 1,
  padding: 0,
  margin: -1,
  overflow: "hidden",
  clip: "rect(0, 0, 0, 0)",
  whiteSpace: "nowrap",
  border: 0,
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
      .vulnasys-activity-row {
        border-bottom: 1px solid ${colors.border};
        padding: 8px 0;
        font-size: 13px;
      }
      .vulnasys-activity-row:last-child {
        border-bottom: none;
      }
      .vulnasys-tag-chip {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(212,175,55,0.08);
        border: 1px solid ${colors.goldSoft};
        color: ${colors.gold};
        border-radius: 999px;
        padding: 3px 10px;
        font-size: 12px;
      }
      .vulnasys-tag-remove {
        background: transparent;
        border: none;
        color: ${colors.gold};
        cursor: pointer;
        font-size: 14px;
        line-height: 1;
        padding: 0;
      }

      @media (max-width: 660px) {
        dl {
          grid-template-columns: 1fr !important;
        }
      }
    `}</style>
  );
}
