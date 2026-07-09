import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api/client";
import DashboardLayout from "../layouts/DashboardLayout";
import Panel from "../components/Panel";

/* CONSTANTS */
const CLIENT_TYPES = ["Commercial", "Internal"];
const REPORT_TYPES = ["CERT-In", "Non CERT-In"];
const ENGAGEMENT_TYPES = ["Black Box", "Grey Box", "White Box"];

const TESTING_STANDARDS = [
  "OWASP Top 10",
  "OWASP MSTG",
  "OWASP MASVS",
  "SANS Top 25",
];

const COMPLIANCE_CONTEXT = [
  "CERT-In",
  "ISO 27001",
  "PCI DSS",
  "RBI",
];

export default function Projects({ user, setUser }) {
  const [projects, setProjects] = useState([]);
  const [showForm, setShowForm] = useState(false);

  /* REQUIRED */
  const [name, setName] = useState("");
  const [clientName, setClientName] = useState("");
  const [environment, setEnvironment] = useState("Prod");

  /* OPTIONAL METADATA */
  const [clientType, setClientType] = useState("");
  const [reportType, setReportType] = useState("");
  const [engagementType, setEngagementType] = useState("");
  const [testingStandards, setTestingStandards] = useState([]);
  const [complianceContext, setComplianceContext] = useState([]);

  const navigate = useNavigate();

  const loadProjects = () => {
    api.get("/projects").then((res) => setProjects(res.data));
  };

  useEffect(() => {
    loadProjects();
  }, []);

  const toggleMulti = (value, list, setList) => {
    setList(
      list.includes(value)
        ? list.filter((v) => v !== value)
        : [...list, value]
    );
  };

  const createProject = async (e) => {
    e.preventDefault();

    await api.post("/projects", {
      name,
      client_name: clientName,
      environment,
      start_date: new Date().toISOString().slice(0, 10),

      client_type: clientType || null,
      report_type: reportType || null,
      engagement_type: engagementType || null,
      testing_standards: testingStandards.length ? testingStandards : null,
      compliance_context: complianceContext.length ? complianceContext : null,
    });

    /* RESET */
    setName("");
    setClientName("");
    setEnvironment("Prod");
    setClientType("");
    setReportType("");
    setEngagementType("");
    setTestingStandards([]);
    setComplianceContext([]);
    setShowForm(false);

    loadProjects();
  };

  return (
    <DashboardLayout user={user} setUser={setUser}>
      <h1 style={{ marginBottom: 28 }}>Projects</h1>

      {/* CREATE PROJECT */}
      <Panel title="Create Project" style={{ marginBottom: 32 }}>
        {!showForm ? (
          <button className="gold-btn" onClick={() => setShowForm(true)}>
            + New Project
          </button>
        ) : (
          <form
            onSubmit={createProject}
            style={{
              display: "grid",
              gap: 14,
              marginTop: 16,
            }}
          >
            {/* REQUIRED */}
            <input
              className="gold-input"
              placeholder="Project Name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />

            <input
              className="gold-input"
              placeholder="Client Name"
              value={clientName}
              onChange={(e) => setClientName(e.target.value)}
              required
            />

            <select
              className="gold-select"
              value={environment}
              onChange={(e) => setEnvironment(e.target.value)}
            >
              <option value="Prod">Production</option>
              <option value="UAT">UAT</option>
              <option value="Dev">Development</option>
            </select>

            {/* OPTIONAL METADATA */}
            <div style={{ marginTop: 18 }}>
              <strong style={{ color: "#d4af37" }}>
                Project Details (Optional)
              </strong>
            </div>

            <select
              className="gold-select"
              value={clientType}
              onChange={(e) => setClientType(e.target.value)}
            >
              <option value="">Client Type</option>
              {CLIENT_TYPES.map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>

            <select
              className="gold-select"
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
            >
              <option value="">Report Type</option>
              {REPORT_TYPES.map((r) => (
                <option key={r}>{r}</option>
              ))}
            </select>

            <select
              className="gold-select"
              value={engagementType}
              onChange={(e) => setEngagementType(e.target.value)}
            >
              <option value="">Engagement Type</option>
              {ENGAGEMENT_TYPES.map((e) => (
                <option key={e}>{e}</option>
              ))}
            </select>

            <div className="checkbox-group">
              <strong>Testing Standards</strong>
              {TESTING_STANDARDS.map((s) => (
                <label key={s}>
                  <input
                    type="checkbox"
                    checked={testingStandards.includes(s)}
                    onChange={() =>
                      toggleMulti(s, testingStandards, setTestingStandards)
                    }
                  />
                  {s}
                </label>
              ))}
            </div>

            <div className="checkbox-group">
              <strong>Compliance Context</strong>
              {COMPLIANCE_CONTEXT.map((c) => (
                <label key={c}>
                  <input
                    type="checkbox"
                    checked={complianceContext.includes(c)}
                    onChange={() =>
                      toggleMulti(c, complianceContext, setComplianceContext)
                    }
                  />
                  {c}
                </label>
              ))}
            </div>

            <div style={{ display: "flex", gap: 12, marginTop: 10 }}>
              <button type="submit" className="gold-btn">
                Create
              </button>
              <button
                type="button"
                className="ghost-btn"
                onClick={() => setShowForm(false)}
              >
                Cancel
              </button>
            </div>
          </form>
        )}
      </Panel>

      {/* ALL PROJECTS */}
      <Panel title="All Projects">
        {projects.map((p) => (
          <div
            key={p.id}
            onClick={() => navigate(`/projects/${p.id}/assets`)}
            className="project-row"
          >
            <strong>{p.name}</strong>
            <div className="project-sub">
              {p.client_name} • {p.environment}
            </div>
          </div>
        ))}
      </Panel>
    </DashboardLayout>
  );
}
