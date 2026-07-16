import { useEffect, useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import DashboardLayout from "../layouts/DashboardLayout";
import Panel from "../components/Panel";
import { colors, spacing, radius } from "../theme/tokens";
import {
  fetchClients,
  fetchClientStats,
  createClient,
  archiveClient,
  restoreClient,
} from "../api/clients";
import { getUsers } from "../api/users";

const FULL_ACCESS_ROLES = ["Admin", "Team Lead", "Project Manager"];
const STATUSES = ["Active", "Prospect", "Archived"];
const FILTER_DEBOUNCE_MS = 400;

const STATUS_COLOR = {
  Active: colors.low,
  Prospect: colors.info,
  Archived: colors.textMuted,
};

export default function Clients({ user, setUser }) {
  const navigate = useNavigate();
  const isElevated = FULL_ACCESS_ROLES.includes(user?.role);

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [industry, setIndustry] = useState("");
  const [includeDeleted, setIncludeDeleted] = useState(false);
  const [sortBy, setSortBy] = useState("name");
  const [sortDir, setSortDir] = useState("asc");
  const [limit] = useState(20);
  const [offset, setOffset] = useState(0);

  const [clients, setClients] = useState(null); // null = loading
  const [total, setTotal] = useState(0);
  const [error, setError] = useState(false);
  const [stats, setStats] = useState(null);

  const [showForm, setShowForm] = useState(false);
  const [formError, setFormError] = useState("");
  const [savingForm, setSavingForm] = useState(false);
  const [name, setName] = useState("");
  const [formIndustry, setFormIndustry] = useState("");
  const [formStatus, setFormStatus] = useState("Active");
  const [accountOwnerId, setAccountOwnerId] = useState("");
  const [ownerOptions, setOwnerOptions] = useState(null); // null = not available (403/unfetched)

  // Debounce free-text search before it reaches the API.
  useEffect(() => {
    const t = setTimeout(() => setSearch(searchInput), FILTER_DEBOUNCE_MS);
    return () => clearTimeout(t);
  }, [searchInput]);

  // Reset to page 1 whenever a filter changes.
  useEffect(() => {
    setOffset(0);
  }, [search, status, industry, includeDeleted, sortBy, sortDir]);

  const load = useCallback(() => {
    fetchClients({
      search: search || undefined,
      status: status || undefined,
      industry: industry || undefined,
      include_deleted: includeDeleted,
      sort_by: sortBy,
      sort_dir: sortDir,
      limit,
      offset,
    })
      .then(({ data, total }) => {
        setClients(data);
        setTotal(total);
        setError(false);
      })
      .catch(() => {
        setClients(null);
        setError(true);
      });
  }, [search, status, industry, includeDeleted, sortBy, sortDir, limit, offset]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    fetchClientStats()
      .then(setStats)
      .catch(() => setStats(null));
  }, []);

  useEffect(() => {
    if (!isElevated) return;
    // Only Admins can list all users today (GET /auth/admin/users). Team
    // Lead/Project Manager have full Client CRUD access but no endpoint
    // exists yet to list users for them, so the Account Owner picker is
    // only offered when the call actually succeeds.
    getUsers()
      .then((res) => setOwnerOptions(res.data))
      .catch(() => setOwnerOptions(null));
  }, [isElevated]);

  function resetForm() {
    setName("");
    setFormIndustry("");
    setFormStatus("Active");
    setAccountOwnerId("");
    setFormError("");
  }

  async function handleCreate(e) {
    e.preventDefault();
    setFormError("");
    setSavingForm(true);
    try {
      await createClient({
        name,
        industry: formIndustry || null,
        status: formStatus,
        account_owner_id: accountOwnerId ? Number(accountOwnerId) : null,
      });
      resetForm();
      setShowForm(false);
      load();
      fetchClientStats().then(setStats).catch(() => {});
    } catch (err) {
      setFormError(err?.response?.data?.detail || "Could not create client.");
    } finally {
      setSavingForm(false);
    }
  }

  async function handleArchive(client) {
    try {
      await archiveClient(client.id);
      load();
      fetchClientStats().then(setStats).catch(() => {});
    } catch {
      // Row action; the row itself will simply not update on failure.
    }
  }

  async function handleRestore(client) {
    try {
      await restoreClient(client.id);
      load();
      fetchClientStats().then(setStats).catch(() => {});
    } catch {
      // Row action; the row itself will simply not update on failure.
    }
  }

  const page = Math.floor(offset / limit) + 1;
  const pageCount = Math.max(1, Math.ceil(total / limit));

  return (
    <DashboardLayout user={user} setUser={setUser}>
      <ClientsStyles />

      <div
        style={{
          display: "flex",
          alignItems: "baseline",
          justifyContent: "space-between",
          flexWrap: "wrap",
          gap: spacing.sm,
          marginBottom: spacing.lg,
        }}
      >
        <h1 style={{ margin: 0 }}>Clients</h1>
        {isElevated && (
          <button
            onClick={() => setShowForm((v) => !v)}
            style={primaryButtonStyle}
          >
            {showForm ? "Cancel" : "+ New Client"}
          </button>
        )}
      </div>

      {stats && (
        <div className="vulnasys-clients-stats" style={{ marginBottom: spacing.lg }}>
          <StatCard label="Total Clients" value={stats.total_clients} />
          <StatCard label="Active" value={stats.by_status.Active ?? 0} color={STATUS_COLOR.Active} />
          <StatCard label="Prospect" value={stats.by_status.Prospect ?? 0} color={STATUS_COLOR.Prospect} />
          <StatCard label="Added Last 30 Days" value={stats.added_last_30_days} color={colors.gold} />
        </div>
      )}

      {showForm && isElevated && (
        <div style={{ marginBottom: spacing.lg }}>
        <Panel title="New Client">
          <form onSubmit={handleCreate} style={{ display: "grid", gap: spacing.sm, maxWidth: 480 }}>
            <label style={fieldLabelStyle} htmlFor="new-client-name">
              Name *
            </label>
            <input
              id="new-client-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              style={inputStyle}
              required
            />

            <label style={fieldLabelStyle} htmlFor="new-client-industry">
              Industry
            </label>
            <input
              id="new-client-industry"
              value={formIndustry}
              onChange={(e) => setFormIndustry(e.target.value)}
              style={inputStyle}
              placeholder="e.g. Finance, Healthcare, Technology"
            />

            <label style={fieldLabelStyle} htmlFor="new-client-status">
              Status
            </label>
            <select
              id="new-client-status"
              value={formStatus}
              onChange={(e) => setFormStatus(e.target.value)}
              style={inputStyle}
            >
              {STATUSES.filter((s) => s !== "Archived").map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>

            {ownerOptions && (
              <>
                <label style={fieldLabelStyle} htmlFor="new-client-owner">
                  Account Owner
                </label>
                <select
                  id="new-client-owner"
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

            <div style={{ display: "flex", gap: spacing.sm, marginTop: spacing.xs }}>
              <button type="submit" disabled={savingForm} style={primaryButtonStyle}>
                {savingForm ? "Creating..." : "Create Client"}
              </button>
            </div>
          </form>
        </Panel>
        </div>
      )}

      <FilterBar
        searchInput={searchInput}
        setSearchInput={setSearchInput}
        status={status}
        setStatus={setStatus}
        industry={industry}
        setIndustry={setIndustry}
        includeDeleted={includeDeleted}
        setIncludeDeleted={setIncludeDeleted}
        sortBy={sortBy}
        setSortBy={setSortBy}
        sortDir={sortDir}
        setSortDir={setSortDir}
      />

      {clients === null && !error && <LoadingTable />}

      {error && (
        <Panel title="Clients">
          <div style={{ color: colors.textMuted, marginBottom: spacing.md }}>
            Unable to load clients. This may be a temporary network or server issue.
          </div>
          <button onClick={load} style={retryButtonStyle}>
            Retry
          </button>
        </Panel>
      )}

      {clients && !error && (
        <Panel>
          {clients.length === 0 ? (
            <div style={{ padding: spacing.lg, color: colors.textMuted, textAlign: "center" }}>
              No clients match your filters yet.
            </div>
          ) : (
            <>
              <div className="vulnasys-clients-table-wrap">
                <table className="vulnasys-clients-table">
                  <thead>
                    <tr>
                      <th>Name</th>
                      <th>Industry</th>
                      <th>Status</th>
                      <th>Owner</th>
                      <th>Tags</th>
                      <th>Contacts</th>
                      <th>Notes</th>
                      {isElevated && <th>Actions</th>}
                    </tr>
                  </thead>
                  <tbody>
                    {clients.map((c) => (
                      <tr
                        key={c.id}
                        onClick={() => navigate(`/clients/${c.id}`)}
                        style={{ cursor: "pointer" }}
                      >
                        <td style={{ color: colors.gold, fontWeight: 600 }}>{c.name}</td>
                        <td>{c.industry || "—"}</td>
                        <td>
                          <StatusBadge status={c.status} archived={!!c.deleted_at} />
                        </td>
                        <td>{c.account_owner_username || "Unassigned"}</td>
                        <td>{c.tags.length ? c.tags.join(", ") : "—"}</td>
                        <td>{c.contact_count}</td>
                        <td>{c.note_count}</td>
                        {isElevated && (
                          <td onClick={(e) => e.stopPropagation()}>
                            {c.deleted_at ? (
                              <button onClick={() => handleRestore(c)} style={rowActionButtonStyle}>
                                Restore
                              </button>
                            ) : (
                              <button onClick={() => handleArchive(c)} style={rowActionButtonStyle}>
                                Archive
                              </button>
                            )}
                          </td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  marginTop: spacing.md,
                  fontSize: 13,
                  color: colors.textMuted,
                }}
              >
                <span>
                  Showing {offset + 1}-{Math.min(offset + limit, total)} of {total}
                </span>
                <div style={{ display: "flex", gap: spacing.sm, alignItems: "center" }}>
                  <button
                    onClick={() => setOffset(Math.max(0, offset - limit))}
                    disabled={offset === 0}
                    style={pagerButtonStyle(offset === 0)}
                  >
                    Previous
                  </button>
                  <span>
                    Page {page} of {pageCount}
                  </span>
                  <button
                    onClick={() => setOffset(offset + limit)}
                    disabled={offset + limit >= total}
                    style={pagerButtonStyle(offset + limit >= total)}
                  >
                    Next
                  </button>
                </div>
              </div>
            </>
          )}
        </Panel>
      )}
    </DashboardLayout>
  );
}

/* ==================== SUBCOMPONENTS ==================== */

function FilterBar({
  searchInput,
  setSearchInput,
  status,
  setStatus,
  industry,
  setIndustry,
  includeDeleted,
  setIncludeDeleted,
  sortBy,
  setSortBy,
  sortDir,
  setSortDir,
}) {
  return (
    <div
      className="vulnasys-clients-filterbar"
      style={{
        display: "flex",
        alignItems: "center",
        gap: spacing.sm,
        flexWrap: "wrap",
        marginBottom: spacing.lg,
      }}
    >
      <label htmlFor="clients-search" style={visuallyHidden}>
        Search clients
      </label>
      <input
        id="clients-search"
        placeholder="Search by name or industry"
        value={searchInput}
        onChange={(e) => setSearchInput(e.target.value)}
        style={{ ...inputStyle, width: 220 }}
      />

      <label htmlFor="clients-status" style={visuallyHidden}>
        Filter by status
      </label>
      <select
        id="clients-status"
        value={status}
        onChange={(e) => setStatus(e.target.value)}
        style={inputStyle}
      >
        <option value="">All statuses</option>
        {STATUSES.map((s) => (
          <option key={s} value={s}>
            {s}
          </option>
        ))}
      </select>

      <label htmlFor="clients-industry" style={visuallyHidden}>
        Filter by industry
      </label>
      <input
        id="clients-industry"
        placeholder="Industry (exact)"
        value={industry}
        onChange={(e) => setIndustry(e.target.value)}
        style={{ ...inputStyle, width: 160 }}
      />

      <label htmlFor="clients-sort-by" style={visuallyHidden}>
        Sort by
      </label>
      <select
        id="clients-sort-by"
        value={sortBy}
        onChange={(e) => setSortBy(e.target.value)}
        style={inputStyle}
      >
        <option value="name">Sort: Name</option>
        <option value="status">Sort: Status</option>
        <option value="industry">Sort: Industry</option>
        <option value="created_at">Sort: Created</option>
        <option value="updated_at">Sort: Updated</option>
      </select>

      <button
        onClick={() => setSortDir(sortDir === "asc" ? "desc" : "asc")}
        style={{ ...inputStyle, cursor: "pointer" }}
        aria-label={`Sort direction: ${sortDir === "asc" ? "ascending" : "descending"}`}
        title={`Sort direction: ${sortDir === "asc" ? "ascending" : "descending"}`}
      >
        {sortDir === "asc" ? "↑ Asc" : "↓ Desc"}
      </button>

      <label
        style={{
          display: "flex",
          alignItems: "center",
          gap: 6,
          fontSize: 13,
          color: colors.textMuted,
        }}
      >
        <input
          type="checkbox"
          checked={includeDeleted}
          onChange={(e) => setIncludeDeleted(e.target.checked)}
        />
        Show archived
      </label>
    </div>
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

function LoadingTable() {
  return (
    <Panel>
      {[1, 2, 3, 4, 5].map((i) => (
        <div
          key={i}
          style={{
            height: 18,
            marginBottom: spacing.sm,
            borderRadius: 6,
            background: "linear-gradient(90deg, #151515 25%, #1f1f1f 37%, #151515 63%)",
            backgroundSize: "400% 100%",
            animation: "skeleton 1.4s ease infinite",
          }}
        />
      ))}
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

function pagerButtonStyle(disabled) {
  return {
    ...rowActionButtonStyle,
    opacity: disabled ? 0.4 : 1,
    cursor: disabled ? "default" : "pointer",
  };
}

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

function ClientsStyles() {
  return (
    <style>{`
      .vulnasys-clients-stats {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: ${spacing.md}px;
      }
      .vulnasys-clients-table-wrap {
        overflow-x: auto;
      }
      .vulnasys-clients-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
      }
      .vulnasys-clients-table th {
        text-align: left;
        color: ${colors.textMuted};
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 0.4px;
        padding: 8px 10px;
        border-bottom: 1px solid ${colors.border};
        white-space: nowrap;
      }
      .vulnasys-clients-table td {
        padding: 10px;
        border-bottom: 1px solid ${colors.border};
        vertical-align: middle;
      }
      .vulnasys-clients-table tbody tr:hover {
        background: rgba(212, 175, 55, 0.05);
      }

      @media (max-width: 900px) {
        .vulnasys-clients-stats {
          grid-template-columns: repeat(2, 1fr);
        }
      }

      @media (max-width: 660px) {
        .vulnasys-clients-stats {
          grid-template-columns: 1fr;
        }
        .vulnasys-clients-filterbar {
          flex-direction: column;
          align-items: stretch;
        }
      }

      @keyframes skeleton {
        0% { background-position: 100% 50%; }
        100% { background-position: 0 50%; }
      }
    `}</style>
  );
}
