import { useEffect, useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import DashboardLayout from "../layouts/DashboardLayout";
import Panel from "../components/Panel";
import { colors, spacing, radius } from "../theme/tokens";
import {
  fetchProjects,
  createProject,
  archiveProject,
  restoreProject,
} from "../api/projects";
import { fetchClients } from "../api/clients";

const FULL_ACCESS_ROLES = ["Admin", "Team Lead", "Project Manager"];
const STATUSES = ["Active", "On Hold", "Closed"];
const ENGAGEMENT_TYPES = ["Black Box", "Grey Box", "White Box"];
const CLIENT_TYPES = ["Commercial", "Internal"];
const REPORT_TYPES = ["CERT-In", "Non CERT-In"];
const TESTING_STANDARDS = ["OWASP Top 10", "OWASP MSTG", "OWASP MASVS", "SANS Top 25"];
const COMPLIANCE_CONTEXT = ["CERT-In", "ISO 27001", "PCI DSS", "RBI"];
const METHODOLOGY_STANDARDS = ["OWASP WSTG", "PTES", "OSSTMM", "NIST", "MITRE ATT&CK"];
const FILTER_DEBOUNCE_MS = 400;

const STATUS_COLOR = {
  Active: colors.low,
  "On Hold": colors.medium,
  Closed: colors.textMuted,
};

export default function Projects({ user, setUser }) {
  const navigate = useNavigate();
  const isElevated = FULL_ACCESS_ROLES.includes(user?.role);

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [engagementType, setEngagementType] = useState("");
  const [includeDeleted, setIncludeDeleted] = useState(false);
  const [sortBy, setSortBy] = useState("created_at");
  const [sortDir, setSortDir] = useState("desc");
  const [limit] = useState(20);
  const [offset, setOffset] = useState(0);

  const [projects, setProjects] = useState(null); // null = loading
  const [total, setTotal] = useState(0);
  const [error, setError] = useState(false);

  const [showForm, setShowForm] = useState(false);
  const [showMoreFields, setShowMoreFields] = useState(false);
  const [formError, setFormError] = useState("");
  const [savingForm, setSavingForm] = useState(false);
  const [clientOptions, setClientOptions] = useState(null);

  const [name, setName] = useState("");
  const [clientId, setClientId] = useState("");
  const [clientName, setClientName] = useState("");
  const [environment, setEnvironment] = useState("Prod");
  const [startDate, setStartDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [endDate, setEndDate] = useState("");
  const [engagementTypeField, setEngagementTypeField] = useState("");
  const [methodologyStandard, setMethodologyStandard] = useState("");
  const [teamLead, setTeamLead] = useState("");
  const [projectOwner, setProjectOwner] = useState("");
  const [clientType, setClientType] = useState("");
  const [reportType, setReportType] = useState("");
  const [testingStandards, setTestingStandards] = useState([]);
  const [complianceContext, setComplianceContext] = useState([]);

  useEffect(() => {
    const t = setTimeout(() => setSearch(searchInput), FILTER_DEBOUNCE_MS);
    return () => clearTimeout(t);
  }, [searchInput]);

  useEffect(() => {
    setOffset(0);
  }, [search, status, engagementType, includeDeleted, sortBy, sortDir]);

  const load = useCallback(() => {
    fetchProjects({
      search: search || undefined,
      status: status || undefined,
      engagement_type: engagementType || undefined,
      include_deleted: includeDeleted,
      sort_by: sortBy,
      sort_dir: sortDir,
      limit,
      offset,
    })
      .then(({ data, total }) => {
        setProjects(data);
        setTotal(total);
        setError(false);
      })
      .catch(() => {
        setProjects(null);
        setError(true);
      });
  }, [search, status, engagementType, includeDeleted, sortBy, sortDir, limit, offset]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (!showForm) return;
    fetchClients({ limit: 200 })
      .then(({ data }) => setClientOptions(data))
      .catch(() => setClientOptions(null));
  }, [showForm]);

  function resetForm() {
    setName("");
    setClientId("");
    setClientName("");
    setEnvironment("Prod");
    setStartDate(new Date().toISOString().slice(0, 10));
    setEndDate("");
    setEngagementTypeField("");
    setMethodologyStandard("");
    setTeamLead("");
    setProjectOwner("");
    setClientType("");
    setReportType("");
    setTestingStandards([]);
    setComplianceContext([]);
    setFormError("");
    setShowMoreFields(false);
  }

  function toggleMulti(value, list, setList) {
    setList(list.includes(value) ? list.filter((v) => v !== value) : [...list, value]);
  }

  function handleClientPick(id) {
    setClientId(id);
    const picked = clientOptions?.find((c) => String(c.id) === String(id));
    if (picked) setClientName(picked.name);
  }

  async function handleCreate(e) {
    e.preventDefault();
    setFormError("");
    setSavingForm(true);
    try {
      await createProject({
        name,
        client_name: clientName,
        client_id: clientId ? Number(clientId) : null,
        environment,
        start_date: startDate,
        end_date: endDate || null,
        engagement_type: engagementTypeField || null,
        methodology_standard: methodologyStandard || null,
        team_lead: teamLead || null,
        project_owner: projectOwner || null,
        client_type: clientType || null,
        report_type: reportType || null,
        testing_standards: testingStandards.length ? testingStandards : null,
        compliance_context: complianceContext.length ? complianceContext : null,
      });
      resetForm();
      setShowForm(false);
      load();
    } catch (err) {
      setFormError(err?.response?.data?.detail || "Could not create project.");
    } finally {
      setSavingForm(false);
    }
  }

  async function handleArchive(project) {
    try {
      await archiveProject(project.id);
      load();
    } catch {
      // Row action; leave the row as-is on failure.
    }
  }

  async function handleRestore(project) {
    try {
      await restoreProject(project.id);
      load();
    } catch {
      // Row action; leave the row as-is on failure.
    }
  }

  const page = Math.floor(offset / limit) + 1;
  const pageCount = Math.max(1, Math.ceil(total / limit));

  return (
    <DashboardLayout user={user} setUser={setUser}>
      <ProjectsStyles />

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
        <h1 style={{ margin: 0 }}>Projects</h1>
        {isElevated && (
          <button onClick={() => setShowForm((v) => !v)} style={primaryButtonStyle}>
            {showForm ? "Cancel" : "+ New Project"}
          </button>
        )}
      </div>

      {showForm && isElevated && (
        <div style={{ marginBottom: spacing.lg }}>
          <Panel title="New Project">
            <form onSubmit={handleCreate} style={{ display: "grid", gap: spacing.sm, maxWidth: 560 }}>
              <label style={fieldLabelStyle} htmlFor="new-project-name">
                Name *
              </label>
              <input
                id="new-project-name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                style={inputStyle}
                required
              />

              {clientOptions && (
                <>
                  <label style={fieldLabelStyle} htmlFor="new-project-client">
                    Link to Client (optional)
                  </label>
                  <select
                    id="new-project-client"
                    value={clientId}
                    onChange={(e) => handleClientPick(e.target.value)}
                    style={inputStyle}
                  >
                    <option value="">No linked client</option>
                    {clientOptions.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </>
              )}

              <label style={fieldLabelStyle} htmlFor="new-project-client-name">
                Client Name *
              </label>
              <input
                id="new-project-client-name"
                value={clientName}
                onChange={(e) => setClientName(e.target.value)}
                style={inputStyle}
                required
              />

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: spacing.sm }}>
                <div style={{ display: "grid", gap: spacing.sm }}>
                  <label style={fieldLabelStyle} htmlFor="new-project-start">
                    Start Date *
                  </label>
                  <input
                    id="new-project-start"
                    type="date"
                    value={startDate}
                    onChange={(e) => setStartDate(e.target.value)}
                    style={inputStyle}
                    required
                  />
                </div>
                <div style={{ display: "grid", gap: spacing.sm }}>
                  <label style={fieldLabelStyle} htmlFor="new-project-end">
                    End Date
                  </label>
                  <input
                    id="new-project-end"
                    type="date"
                    value={endDate}
                    onChange={(e) => setEndDate(e.target.value)}
                    style={inputStyle}
                  />
                </div>
              </div>

              <label style={fieldLabelStyle} htmlFor="new-project-env">
                Environment
              </label>
              <select id="new-project-env" value={environment} onChange={(e) => setEnvironment(e.target.value)} style={inputStyle}>
                <option value="Prod">Production</option>
                <option value="UAT">UAT</option>
                <option value="Dev">Development</option>
              </select>

              <label style={fieldLabelStyle} htmlFor="new-project-type">
                Engagement Type
              </label>
              <select
                id="new-project-type"
                value={engagementTypeField}
                onChange={(e) => setEngagementTypeField(e.target.value)}
                style={inputStyle}
              >
                <option value="">None</option>
                {ENGAGEMENT_TYPES.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>

              <label style={fieldLabelStyle} htmlFor="new-project-methodology">
                Methodology Standard
              </label>
              <select
                id="new-project-methodology"
                value={methodologyStandard}
                onChange={(e) => setMethodologyStandard(e.target.value)}
                style={inputStyle}
              >
                <option value="">None</option>
                {METHODOLOGY_STANDARDS.map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>

              <button
                type="button"
                onClick={() => setShowMoreFields((v) => !v)}
                style={{ ...rowActionButtonStyle, justifySelf: "start" }}
              >
                {showMoreFields ? "Hide additional details" : "Show additional details"}
              </button>

              {showMoreFields && (
                <>
                  <label style={fieldLabelStyle} htmlFor="new-project-lead">
                    Team Lead (name)
                  </label>
                  <input
                    id="new-project-lead"
                    value={teamLead}
                    onChange={(e) => setTeamLead(e.target.value)}
                    style={inputStyle}
                    placeholder="Real assignment happens in the Team tab after creation"
                  />

                  <label style={fieldLabelStyle} htmlFor="new-project-owner">
                    Project Owner (name)
                  </label>
                  <input
                    id="new-project-owner"
                    value={projectOwner}
                    onChange={(e) => setProjectOwner(e.target.value)}
                    style={inputStyle}
                  />

                  <label style={fieldLabelStyle} htmlFor="new-project-client-type">
                    Client Type
                  </label>
                  <select
                    id="new-project-client-type"
                    value={clientType}
                    onChange={(e) => setClientType(e.target.value)}
                    style={inputStyle}
                  >
                    <option value="">None</option>
                    {CLIENT_TYPES.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>

                  <label style={fieldLabelStyle} htmlFor="new-project-report-type">
                    Report Type
                  </label>
                  <select
                    id="new-project-report-type"
                    value={reportType}
                    onChange={(e) => setReportType(e.target.value)}
                    style={inputStyle}
                  >
                    <option value="">None</option>
                    {REPORT_TYPES.map((r) => (
                      <option key={r} value={r}>
                        {r}
                      </option>
                    ))}
                  </select>

                  <div className="vulnasys-checkbox-group">
                    <span style={fieldLabelStyle}>Testing Standards</span>
                    {TESTING_STANDARDS.map((s) => (
                      <label key={s} className="vulnasys-checkbox-label">
                        <input
                          type="checkbox"
                          checked={testingStandards.includes(s)}
                          onChange={() => toggleMulti(s, testingStandards, setTestingStandards)}
                        />
                        {s}
                      </label>
                    ))}
                  </div>

                  <div className="vulnasys-checkbox-group">
                    <span style={fieldLabelStyle}>Compliance Context</span>
                    {COMPLIANCE_CONTEXT.map((c) => (
                      <label key={c} className="vulnasys-checkbox-label">
                        <input
                          type="checkbox"
                          checked={complianceContext.includes(c)}
                          onChange={() => toggleMulti(c, complianceContext, setComplianceContext)}
                        />
                        {c}
                      </label>
                    ))}
                  </div>
                </>
              )}

              {formError && <div style={{ color: colors.critical, fontSize: 13 }}>{formError}</div>}

              <div style={{ display: "flex", gap: spacing.sm, marginTop: spacing.xs }}>
                <button type="submit" disabled={savingForm} style={primaryButtonStyle}>
                  {savingForm ? "Creating..." : "Create Project"}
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
        engagementType={engagementType}
        setEngagementType={setEngagementType}
        includeDeleted={includeDeleted}
        setIncludeDeleted={setIncludeDeleted}
        sortBy={sortBy}
        setSortBy={setSortBy}
        sortDir={sortDir}
        setSortDir={setSortDir}
      />

      {projects === null && !error && <LoadingTable />}

      {error && (
        <Panel title="Projects">
          <div style={{ color: colors.textMuted, marginBottom: spacing.md }}>
            Unable to load projects. This may be a temporary network or server issue.
          </div>
          <button onClick={load} style={retryButtonStyle}>
            Retry
          </button>
        </Panel>
      )}

      {projects && !error && (
        <Panel>
          {projects.length === 0 ? (
            <div style={{ padding: spacing.lg, color: colors.textMuted, textAlign: "center" }}>
              No projects match your filters yet.
            </div>
          ) : (
            <>
              <div className="vulnasys-projects-table-wrap">
                <table className="vulnasys-projects-table">
                  <thead>
                    <tr>
                      <th>Name</th>
                      <th>Client</th>
                      <th>Type</th>
                      <th>Status</th>
                      <th>Lead</th>
                      <th>Start / End</th>
                      <th>Open Findings</th>
                      <th>% Complete</th>
                      {isElevated && <th>Actions</th>}
                    </tr>
                  </thead>
                  <tbody>
                    {projects.map((p) => (
                      <tr key={p.id} onClick={() => navigate(`/projects/${p.id}`)} style={{ cursor: "pointer" }}>
                        <td style={{ color: colors.gold, fontWeight: 600 }}>
                          {p.name}
                          {p.at_risk && (
                            <span className="vulnasys-at-risk-badge" title="Findings-to-close velocity vs. days remaining">
                              At Risk
                            </span>
                          )}
                        </td>
                        <td>{p.client_name}</td>
                        <td>{p.engagement_type || "—"}</td>
                        <td>
                          <StatusBadge status={p.status} archived={!!p.deleted_at} />
                        </td>
                        <td>{p.team_lead || "—"}</td>
                        <td>
                          {p.start_date || "—"}
                          {p.end_date ? ` → ${p.end_date}` : ""}
                        </td>
                        <td>{p.open_findings_count}</td>
                        <td>{p.checklist_coverage_pct}%</td>
                        {isElevated && (
                          <td onClick={(e) => e.stopPropagation()}>
                            {p.deleted_at ? (
                              <button onClick={() => handleRestore(p)} style={rowActionButtonStyle}>
                                Restore
                              </button>
                            ) : (
                              <button onClick={() => handleArchive(p)} style={rowActionButtonStyle}>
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
  engagementType,
  setEngagementType,
  includeDeleted,
  setIncludeDeleted,
  sortBy,
  setSortBy,
  sortDir,
  setSortDir,
}) {
  return (
    <div
      className="vulnasys-projects-filterbar"
      style={{
        display: "flex",
        alignItems: "center",
        gap: spacing.sm,
        flexWrap: "wrap",
        marginBottom: spacing.lg,
      }}
    >
      <label htmlFor="projects-search" style={visuallyHidden}>
        Search projects
      </label>
      <input
        id="projects-search"
        placeholder="Search by name or client"
        value={searchInput}
        onChange={(e) => setSearchInput(e.target.value)}
        style={{ ...inputStyle, width: 220 }}
      />

      <label htmlFor="projects-status" style={visuallyHidden}>
        Filter by status
      </label>
      <select id="projects-status" value={status} onChange={(e) => setStatus(e.target.value)} style={inputStyle}>
        <option value="">All statuses</option>
        {STATUSES.map((s) => (
          <option key={s} value={s}>
            {s}
          </option>
        ))}
      </select>

      <label htmlFor="projects-type" style={visuallyHidden}>
        Filter by engagement type
      </label>
      <select id="projects-type" value={engagementType} onChange={(e) => setEngagementType(e.target.value)} style={inputStyle}>
        <option value="">All types</option>
        {ENGAGEMENT_TYPES.map((t) => (
          <option key={t} value={t}>
            {t}
          </option>
        ))}
      </select>

      <label htmlFor="projects-sort-by" style={visuallyHidden}>
        Sort by
      </label>
      <select id="projects-sort-by" value={sortBy} onChange={(e) => setSortBy(e.target.value)} style={inputStyle}>
        <option value="created_at">Sort: Created</option>
        <option value="name">Sort: Name</option>
        <option value="status">Sort: Status</option>
        <option value="client_name">Sort: Client</option>
        <option value="start_date">Sort: Start Date</option>
        <option value="end_date">Sort: End Date</option>
      </select>

      <button
        onClick={() => setSortDir(sortDir === "asc" ? "desc" : "asc")}
        style={{ ...inputStyle, cursor: "pointer" }}
        aria-label={`Sort direction: ${sortDir === "asc" ? "ascending" : "descending"}`}
        title={`Sort direction: ${sortDir === "asc" ? "ascending" : "descending"}`}
      >
        {sortDir === "asc" ? "↑ Asc" : "↓ Desc"}
      </button>

      <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 13, color: colors.textMuted }}>
        <input type="checkbox" checked={includeDeleted} onChange={(e) => setIncludeDeleted(e.target.checked)} />
        Show archived
      </label>
    </div>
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

function ProjectsStyles() {
  return (
    <style>{`
      .vulnasys-projects-table-wrap {
        overflow-x: auto;
      }
      .vulnasys-projects-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
      }
      .vulnasys-projects-table th {
        text-align: left;
        color: ${colors.textMuted};
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 0.4px;
        padding: 8px 10px;
        border-bottom: 1px solid ${colors.border};
        white-space: nowrap;
      }
      .vulnasys-projects-table td {
        padding: 10px;
        border-bottom: 1px solid ${colors.border};
        vertical-align: middle;
      }
      .vulnasys-projects-table tbody tr:hover {
        background: rgba(212, 175, 55, 0.05);
      }
      .vulnasys-at-risk-badge {
        display: inline-block;
        margin-left: 8px;
        padding: 1px 8px;
        border-radius: 999px;
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 0.3px;
        text-transform: uppercase;
        color: ${colors.critical};
        border: 1px solid ${colors.critical};
      }
      .vulnasys-checkbox-group {
        display: flex;
        flex-direction: column;
        gap: 4px;
      }
      .vulnasys-checkbox-label {
        display: flex;
        align-items: center;
        gap: 6px;
        font-size: 13px;
        color: ${colors.text};
      }

      @media (max-width: 660px) {
        .vulnasys-projects-filterbar {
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
