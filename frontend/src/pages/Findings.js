import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import api from "../api/client";
import DashboardLayout from "../layouts/DashboardLayout";
import Panel from "../components/Panel";

/* SAFE CONSTANTS */
const SEVERITIES = ["Low", "Medium", "High", "Critical"];
const STATUSES = ["Open", "Fixed", "Retest"];
const CVSS_METRICS = {
  AV: ["N", "A", "L", "P"], // Attack Vector
  AC: ["L", "H"],          // Attack Complexity
  PR: ["N", "L", "H"],     // Privileges Required
  UI: ["N", "R"],          // User Interaction
  S: ["U", "C"],           // Scope
  C: ["N", "L", "H"],      // Confidentiality
  I: ["N", "L", "H"],      // Integrity
  A: ["N", "L", "H"],      // Availability
};

/* UI-ONLY (NO BACKEND SUBMIT) */
const EASE_OF_EXPLOITATION = ["Low", "Medium", "High"];

export default function Findings({ user, setUser }) {
  const { assetId } = useParams();
  const navigate = useNavigate();

  const [findings, setFindings] = useState([]);
  const [selected, setSelected] = useState(null);

  const [severityFilter, setSeverityFilter] = useState("All");
  const [statusFilter, setStatusFilter] = useState("All");

  /* ADD FINDING */
  const [showAdd, setShowAdd] = useState(false);
  const [title, setTitle] = useState("");
  const [severity, setSeverity] = useState("High");
  const [description, setDescription] = useState("");

  /* DETAILS – BACKEND SAFE */
  const [status, setStatus] = useState("");
  const [cwe, setCwe] = useState("");
  const [owasp, setOwasp] = useState("");

  /* DETAILS – UI ONLY */
  const [impact, setImpact] = useState("");
  const [recommendation, setRecommendation] = useState("");
  const [ease, setEase] = useState("");
  const [cvssScore, setCvssScore] = useState("");
  const [cvssVector, setCvssVector] = useState("");

  const [cvss, setCvss] = useState({
  AV: "N",
  AC: "L",
  PR: "N",
  UI: "N",
  S: "U",
  C: "N",
  I: "N",
  A: "N",
});

const [showCvssModal, setShowCvssModal] = useState(false);

useEffect(() => {
  if (showCvssModal) {
    document.body.style.overflow = "hidden";
  } else {
    document.body.style.overflow = "auto";
  }

  return () => {
    document.body.style.overflow = "auto";
  };
}, [showCvssModal]);

  const loadFindings = () => {
    api.get(`/findings?asset_id=${assetId}`).then((res) => {
      setFindings(res.data);
    });
  };

  useEffect(() => {
    loadFindings();
  }, [assetId]);

  const filtered = findings.filter((f) => {
    if (severityFilter !== "All" && f.severity !== severityFilter) return false;
    if (statusFilter !== "All" && f.status !== statusFilter) return false;
    return true;
  });

  const submitFinding = async (e) => {
    e.preventDefault();

    await api.post("/findings", {
      asset_id: assetId,
      title,
      severity,
      description,
    });

    setTitle("");
    setSeverity("High");
    setDescription("");
    setShowAdd(false);
    loadFindings();
  };

  const openDetails = (f) => {
    setSelected(f);
    setStatus(f.status);
    setCwe(f.cwe_id || "");
    setOwasp(f.owasp_category || "");
    setDescription(f.description || "");
    setImpact("");
    setRecommendation("");
    setEase("");
    setCvssScore("");
    setCvssVector("");
  };

  const saveDetails = async () => {
    if (!selected) return;

    await api.patch(`/findings/${selected.id}`, {
      status,
      cwe_id: cwe || null,
      owasp_category: owasp || null,
    });

    loadFindings();
  };

  /* CVSS AUTO CALC – UI ONLY */
useEffect(() => {
  const vector = `CVSS:3.1/AV:${cvss.AV}/AC:${cvss.AC}/PR:${cvss.PR}/UI:${cvss.UI}/S:${cvss.S}/C:${cvss.C}/I:${cvss.I}/A:${cvss.A}`;
  setCvssVector(vector);

  let score = 0;
  if (cvss.C === "H") score += 2;
  if (cvss.I === "H") score += 2;
  if (cvss.A === "H") score += 2;
  if (cvss.AV === "N") score += 2;
  if (cvss.AC === "L") score += 1;

  setCvssScore(Math.min(score, 10).toFixed(1));
}, [cvss]);

  const severityBg = (s) => {
    if (s === "Critical") return "#7a1f1f";
    if (s === "High") return "#8a4b1e";
    if (s === "Medium") return "#6b5d1e";
    return "#2e6b3f";
  };

  return (
    <DashboardLayout user={user} setUser={setUser}>
      {/* HEADER */}
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 18 }}>
        <button className="back-btn" onClick={() => navigate(-1)}>
          ← Back to Assets
        </button>

<div style={{ display: "flex", gap: 10 }}>
  <button className="gold-btn" onClick={() => setShowAdd(true)}>
    + Add Finding
  </button>

  <button className="ghost-btn" onClick={() => setShowCvssModal(true)}>
    CVSS Calculator
  </button>
</div>

      </div>

      <h1>Findings</h1>

      {/* ADD FINDING */}
      {showAdd && (
        <Panel title="Add Finding">
          <form onSubmit={submitFinding} style={{ display: "grid", gap: 12 }}>
            <input
              className="gold-input"
              placeholder="Finding title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
            />

            <select
              className="gold-select"
              value={severity}
              onChange={(e) => setSeverity(e.target.value)}
            >
              {SEVERITIES.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>

            <textarea
              className="gold-input"
              rows={4}
              placeholder="Short description"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />

            <div style={{ display: "flex", gap: 10 }}>
              <button className="gold-btn" type="submit">Create</button>
              <button className="ghost-btn" type="button" onClick={() => setShowAdd(false)}>
                Cancel
              </button>
            </div>
          </form>
        </Panel>
      )}

      {/* FILTERS */}
      <Panel title="Filters">
        <div className="filter-bar">
          <select
            className="gold-select"
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
          >
            <option>All</option>
            {SEVERITIES.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>

          <select
            className="gold-select"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option>All</option>
            {STATUSES.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </div>
      </Panel>

      {/* FINDINGS LIST */}
      <Panel title="Findings List">
        {filtered.length === 0 && <div className="project-sub">No findings found.</div>}

        {filtered.map((f) => (
          <div key={f.id} className="finding-row" onClick={() => openDetails(f)}>
            <strong>{f.title}</strong>

            <div className="finding-sub" style={{ display: "flex", gap: 10 }}>
              <span className="pill" style={{ background: severityBg(f.severity) }}>
                {f.severity}
              </span>
              <span className="pill ghost">{f.status}</span>
            </div>
          </div>
        ))}
      </Panel>

      {/* FINDING DETAILS */}
      {selected && (
        <Panel title="Finding Details">
          <div style={{ display: "grid", gap: 24 }}>
            <div>
              <h3>Overview</h3>
              <strong>{selected.title}</strong>
            </div>

            <div>
              <h3>Status</h3>
              <select
                className="gold-select"
                value={status}
                onChange={(e) => setStatus(e.target.value)}
              >
                {STATUSES.map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
            </div>

            <div>
              <h3>Classification</h3>
              <input
                className="gold-input"
                placeholder="CWE ID (e.g. CWE-79)"
                value={cwe}
                onChange={(e) => setCwe(e.target.value)}
              />
              <input
                className="gold-input"
                placeholder="OWASP Category (e.g. A03:2021 Injection)"
                value={owasp}
                onChange={(e) => setOwasp(e.target.value)}
              />
            </div>

            <div style={{ gridColumn: "1 / -1" }}>
  <h3>Description</h3>
  <textarea
    className="gold-input"
    rows={8}
    placeholder="Detailed vulnerability description"
    value={description}
    onChange={(e) => setDescription(e.target.value)}
    style={{ width: "100%", resize: "vertical" }}
  />
</div>

            <div style={{ gridColumn: "1 / -1" }}>
  <h3>Impact</h3>
  <textarea
    className="gold-input"
    rows={8}
    placeholder="Business & technical impact"
    value={impact}
    onChange={(e) => setImpact(e.target.value)}
    style={{ width: "100%", resize: "vertical" }}
  />
</div>

<div style={{ gridColumn: "1 / -1" }}>
  <h3>Recommendation</h3>
  <textarea
    className="gold-input"
    rows={8}
    placeholder="Remediation guidance"
    value={recommendation}
    onChange={(e) => setRecommendation(e.target.value)}
    style={{ width: "100%", resize: "vertical" }}
  />
</div>

            <div>
              <h3>Ease of Exploitation</h3>
              <select
                className="gold-select"
                value={ease}
                onChange={(e) => setEase(e.target.value)}
                style={{ maxWidth: 260 }}
              >
                <option value="">Select</option>
                {EASE_OF_EXPLOITATION.map((e) => (
                  <option key={e}>{e}</option>
                ))}
              </select>
            </div>

            <div>
              <h3>CVSS</h3>
              <div style={{ display: "grid", gridTemplateColumns: "160px 1fr", gap: 12 }}>
                <input
                  className="gold-input"
                  placeholder="CVSS Score"
                  value={cvssScore}
                  readOnly
                />
                <input
                  className="gold-input"
                  placeholder="CVSS Vector"
                  value={cvssVector}
                  readOnly
                />
              </div>
            </div>

            <div style={{ display: "flex", gap: 12 }}>
              <button className="gold-btn" onClick={saveDetails}>Save</button>
              <button className="ghost-btn" onClick={() => setSelected(null)}>Close</button>
            </div>
          </div>
        </Panel>
      )}
      {showCvssModal && (
  <div className="modal-overlay">
    <div className="modal-panel">
      <h2>CVSS v3.1 Calculator</h2>

      <div className="cvss-fields-grid"
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(4, 1fr)",
          gap: 10,
        }}
      >
<div className="cvss-field">
  <div className="cvss-label">Attack Vector (AV)</div>

  <select
    className="gold-select"
    value={cvss.AV}
    onChange={(e) => setCvss({ ...cvss, AV: e.target.value })}
  >
    <option value="N">Network</option>
    <option value="A">Adjacent</option>
    <option value="L">Local</option>
    <option value="P">Physical</option>
  </select>
</div>

<div className="cvss-field">
  <div className="cvss-label">Attack Complexity (AC)</div>

  <select
    className="gold-select"
    value={cvss.AC}
    onChange={(e) => setCvss({ ...cvss, AC: e.target.value })}
  >
    <option value="L">Low</option>
    <option value="H">High</option>
  </select>
</div>

<div className="cvss-field">
  <div className="cvss-label">Privileges Required (PR)</div>

  <select
    className="gold-select"
    value={cvss.PR}
    onChange={(e) => setCvss({ ...cvss, PR: e.target.value })}
  >
    <option value="N">None</option>
    <option value="L">Low</option>
    <option value="H">High</option>
  </select>
</div>

<div className="cvss-field">
  <div className="cvss-label">User Interaction (UI)</div>
  
  <select
    className="gold-select"
    value={cvss.UI}
    onChange={(e) => setCvss({ ...cvss, UI: e.target.value })}
  >
    <option value="N">None</option>
    <option value="R">Required</option>
  </select>
</div>

<div className="cvss-field">
  <div className="cvss-label">Scope (S)</div>
  
  <select
    className="gold-select"
    value={cvss.S}
    onChange={(e) => setCvss({ ...cvss, S: e.target.value })}
  >
    <option value="U">Unchanged</option>
    <option value="C">Changed</option>
  </select>
</div>

<div className="cvss-field">
  <div className="cvss-label">Confidentiality (C)</div>
  
  <select
    className="gold-select"
    value={cvss.C}
    onChange={(e) => setCvss({ ...cvss, C: e.target.value })}
  >
    <option value="N">None</option>
    <option value="L">Low</option>
    <option value="H">High</option>
  </select>
</div>

<div className="cvss-field">
  <div className="cvss-label">Integrity (I)</div>
  
  <select
    className="gold-select"
    value={cvss.I}
    onChange={(e) => setCvss({ ...cvss, I: e.target.value })}
  >
    <option value="N">None</option>
    <option value="L">Low</option>
    <option value="H">High</option>
  </select>
</div>

<div className="cvss-field">
  <div className="cvss-label">Availability (A)</div>
  
  <select
    className="gold-select"
    value={cvss.A}
    onChange={(e) => setCvss({ ...cvss, A: e.target.value })}
  >
    <option value="N">None</option>
    <option value="L">Low</option>
    <option value="H">High</option>
  </select>
</div>
  
      </div>

<div className="cvss-summary">

  {/* CVSS SCORE */}
  <div
    key={cvssScore}
    className="cvss-score"
    data-severity={
      cvssScore >= 9 ? "critical" :
      cvssScore >= 7 ? "high" :
      cvssScore >= 4 ? "medium" : "low"
    }
  >
    {cvssScore}
  </div>

  {/* SEVERITY BADGE */}
  <div
    className={`cvss-severity ${
      cvssScore >= 9 ? "critical" :
      cvssScore >= 7 ? "high" :
      cvssScore >= 4 ? "medium" : "low"
    }`}
  >
    {
      cvssScore >= 9 ? "Critical" :
      cvssScore >= 7 ? "High" :
      cvssScore >= 4 ? "Medium" : "Low"
    }
  </div>

  {/* CVSS VECTOR + COPY */}
  <div className="cvss-vector-row">
    <span>{cvssVector}</span>

    <button
      className="ghost-btn"
      onClick={() => navigator.clipboard.writeText(cvssVector)}
    >
      Copy
    </button>
  </div>

</div>

      <div style={{ display: "flex", gap: 12, marginTop: 16 }}>
        <button className="gold-btn" onClick={() => setShowCvssModal(false)}>
          Apply
        </button>
        <button className="ghost-btn" onClick={() => setShowCvssModal(false)}>
          Close
        </button>
      </div>
    </div>
  </div>
)}
    </DashboardLayout>
  );
}
