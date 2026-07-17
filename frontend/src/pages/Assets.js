import { useCallback, useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import api from "../api/client";
import DashboardLayout from "../layouts/DashboardLayout";
import Panel from "../components/Panel";

/* SAFE CONSTANTS */
const ASSET_TYPES = ["Web", "API", "Mobile", "Cloud", "Network"];
const ENVIRONMENTS = ["Prod", "UAT", "Dev"];

/* Module 4 -- Business Criticality pill coloring, matches the tone
   convention used throughout the Asset Workspace (see
   pages/AssetWorkspace/shared.js criticalityTone). */
const CRITICALITY_COLOR = {
  Critical: "#ff4d4f",
  High: "#fa8c16",
  Medium: "#fadb14",
  Low: "#52c41a",
};

export default function Assets({ user, setUser }) {
  const { projectId } = useParams();
  const navigate = useNavigate();

  const [assets, setAssets] = useState([]);
  const [showForm, setShowForm] = useState(false);

  /* EXISTING REQUIRED */
  const [name, setName] = useState("");
  const [assetType, setAssetType] = useState("Web");
  const [identifier, setIdentifier] = useState("");

  /* SAFE OPTIONAL */
  const [environment, setEnvironment] = useState("Prod");
  const [version, setVersion] = useState("");
  const [authentication, setAuthentication] = useState(false);
  const [inScope, setInScope] = useState(true);
  const [notes, setNotes] = useState("");

  const loadAssets = useCallback(() => {
    api.get(`/assets?project_id=${projectId}`).then((res) => {
      setAssets(res.data);
    });
  }, [projectId]);

  useEffect(() => {
    loadAssets();
  }, [loadAssets]);

  const createAsset = async (e) => {
    e.preventDefault();

    await api.post("/assets", {
      project_id: projectId,
      name,
      asset_type: assetType,
      identifier,
      environment,
      version: version || null,
      authentication_required: authentication,
      in_scope: inScope,
      notes: notes || null,
    });

    setName("");
    setAssetType("Web");
    setIdentifier("");
    setEnvironment("Prod");
    setVersion("");
    setAuthentication(false);
    setInScope(true);
    setNotes("");

    setShowForm(false);
    loadAssets();
  };

  return (
    <DashboardLayout user={user} setUser={setUser}>
      
      <div className="asset-header">
  <button className="back-btn" onClick={() => navigate(-1)}>
    ← Back to Projects
  </button>

  <button className="gold-btn" onClick={() => setShowForm(true)}>
    + Add Asset
  </button>
</div>


      <h1 style={{ marginBottom: 16 }}>Assets</h1>

      {/* ADD ASSET BUTTON */}
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <button className="gold-btn" onClick={() => setShowForm(true)}>
          + Add Asset
        </button>
      </div>

      {/* ADD ASSET FORM */}
      {showForm && (
        <Panel title="Add Asset">
          <form onSubmit={createAsset} style={{ display: "grid", gap: 12 }}>
            <input
              className="gold-input"
              placeholder="Asset name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />

            <select
              className="gold-select"
              value={assetType}
              onChange={(e) => setAssetType(e.target.value)}
            >
              {ASSET_TYPES.map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>

            <input
              className="gold-input"
              placeholder="URL / IP / Package / Identifier"
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              required
            />

            <select
              className="gold-select"
              value={environment}
              onChange={(e) => setEnvironment(e.target.value)}
            >
              {ENVIRONMENTS.map((e) => (
                <option key={e}>{e}</option>
              ))}
            </select>

            <input
              className="gold-input"
              placeholder="Version (optional)"
              value={version}
              onChange={(e) => setVersion(e.target.value)}
            />

            <div className="checkbox-group">
              <label>
                <input
                  type="checkbox"
                  checked={authentication}
                  onChange={(e) => setAuthentication(e.target.checked)}
                />
                Authentication Required
              </label>

              <label>
                <input
                  type="checkbox"
                  checked={inScope}
                  onChange={(e) => setInScope(e.target.checked)}
                />
                In Scope
              </label>
            </div>

            <textarea
              className="gold-input"
              placeholder="Notes (optional)"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
            />

            <div style={{ display: "flex", gap: 10 }}>
              <button className="gold-btn" type="submit">
                Create
              </button>
              <button
                className="ghost-btn"
                type="button"
                onClick={() => setShowForm(false)}
              >
                Cancel
              </button>
            </div>
          </form>
        </Panel>
      )}

      {/* ASSET LIST */}
      <Panel title="Project Assets">
        {assets.length === 0 && (
          <div className="project-sub">No assets added yet.</div>
        )}

        {assets.map((a) => (
          <div
  key={a.id}
  className="asset-row"
  onClick={() => navigate(`/assets/${a.id}`)}
  style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12 }}
>
  <div>
    <strong>{a.name}</strong>

    <div className="asset-sub">
      <span>{a.asset_type}</span>
      <span>•</span>
      <span>{a.environment}</span>

      <span
        className={`pill ${
          a.in_scope ? "pill-scope-in" : "pill-scope-out"
        }`}
      >
        {a.in_scope ? "In Scope" : "Out of Scope"}
      </span>

      {a.authentication_required && (
        <span className="pill pill-auth">Auth</span>
      )}

      {a.business_criticality && (
        <span
          className="pill"
          style={{
            borderColor: CRITICALITY_COLOR[a.business_criticality] || "#9a9a9a",
            color: CRITICALITY_COLOR[a.business_criticality] || "#9a9a9a",
          }}
        >
          {a.business_criticality}
        </span>
      )}

      {a.status && <span className="pill">{a.status}</span>}

      {a.owner_username && (
        <span style={{ color: "#9a9a9a", fontSize: 12 }}>Owner: {a.owner_username}</span>
      )}
    </div>
  </div>

  <button
    className="ghost-btn"
    onClick={(e) => {
      e.stopPropagation();
      navigate(`/assets/${a.id}/findings`);
    }}
    style={{ flexShrink: 0 }}
  >
    Findings &rarr;
  </button>
</div>
        ))}
      </Panel>
    </DashboardLayout>
  );
}
