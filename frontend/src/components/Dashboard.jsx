import { useEffect, useState } from "react";

const BASE_URL = "http://127.0.0.1:8000";

export default function Dashboard({ setActiveView }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${BASE_URL}/dashboard`)
      .then(r => r.json())
      .then(setStats)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  function riskClass(risk) {
    if (risk === "high") return "risk-high";
    if (risk === "medium") return "risk-medium";
    if (risk === "low") return "risk-low";
    return "";
  }

  function formatTimestamp(ts) {
    if (!ts) return "";
    const d = new Date(ts);
    return d.toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
  }

  if (loading) return <p className="loading-text">Loading dashboard...</p>;
  if (!stats) return <p className="no-results">Could not load dashboard data.</p>;

  return (
    <div>
      <h1 className="page-title">Dashboard</h1>
      <p className="page-subtitle">Overview of compliance assessments and regulatory coverage</p>

      <div className="quick-actions">
        <div className="quick-action-btn" onClick={() => setActiveView("project")}>
          + New Assessment
          <span className="qa-sub">Analyze a new AI project for compliance</span>
        </div>
        <div className="quick-action-btn" onClick={() => setActiveView("knowledge")}>
          📚 Browse Regulations
          <span className="qa-sub">Explore the regulatory knowledge base</span>
        </div>
      </div>

      <div className="stat-grid">
        <div className="stat-card">
          <div className="stat-card-label">Total Assessments</div>
          <div className="stat-card-value">{stats.total_assessments}</div>
        </div>
        <div className="stat-card">
          <div className="stat-card-label">High Risk</div>
          <div className="stat-card-value risk-high">{stats.risk_breakdown.high}</div>
        </div>
        <div className="stat-card">
          <div className="stat-card-label">Medium Risk</div>
          <div className="stat-card-value risk-medium">{stats.risk_breakdown.medium}</div>
        </div>
        <div className="stat-card">
          <div className="stat-card-label">Low Risk</div>
          <div className="stat-card-value risk-low">{stats.risk_breakdown.low}</div>
        </div>
        <div className="stat-card">
          <div className="stat-card-label">Regulations Covered</div>
          <div className="stat-card-value">{stats.regulations_covered}</div>
        </div>
      </div>

      <div className="dashboard-columns">
        <div className="dashboard-panel">
          <div className="section-heading" style={{ marginTop: 0 }}>Recent Assessments</div>
          {stats.recent_assessments.length === 0 && <p className="no-results">No assessments yet.</p>}
          {stats.recent_assessments.map((a, i) => (
            <div key={i} className="assessment-row">
              <div className="assessment-row-top">
                <span className={`risk-badge ${riskClass(a.risk_level)}`}>
                  {a.risk_level === "N/A" ? "OUT OF SCOPE" : a.risk_level?.toUpperCase()}
                </span>
                <span className="assessment-timestamp">{formatTimestamp(a.timestamp)}</span>
              </div>
              <div className="assessment-desc">{a.project_description}</div>
              {a.applicable_regulations.length > 0 && (
                <div>
                  {a.applicable_regulations.map((r, j) => (
                    <span key={j} className="tag tag-category">{r}</span>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>

        <div className="dashboard-panel">
          <div className="section-heading" style={{ marginTop: 0 }}>Recent Regulation Updates</div>
          {stats.recent_regulation_updates.map((r, i) => (
            <div key={i} className="reg-update-row">
              <div>
                <strong>{r.document_name.replace(/_/g, " ")}</strong>
                <br />
                <span style={{ color: "#6b6f80", fontSize: 12.5 }}>{r.country_region} · {r.category}</span>
              </div>
              <span className="tag tag-region">{r.year}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
