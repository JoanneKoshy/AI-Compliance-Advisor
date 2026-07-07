import { useState } from "react";
import { analyzeProject, downloadPdf } from "../api";

export default function ProjectAnalysis() {
  const [description, setDescription] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState(null);

  async function handleAnalyze() {
    if (!description.trim()) return;
    setLoading(true);
    setResult(null);
    setError(null);
    try {
      const data = await analyzeProject(description);
      setResult(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleDownload() {
    setDownloading(true);
    try {
      await downloadPdf(description);
    } catch (e) {
      setError(e.message);
    } finally {
      setDownloading(false);
    }
  }

  function riskClass(risk) {
    if (risk === "high") return "risk-high";
    if (risk === "medium") return "risk-medium";
    return "risk-low";
  }

  return (
    <div>
      <h1 className="page-title">Project Analysis</h1>
      <p className="page-subtitle">Describe your AI project to get a compliance analysis</p>

      <div className="project-input-card">
        <textarea
          placeholder="e.g. We are building an AI-powered hiring tool that screens resumes for a company in Germany and India..."
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />
        <div className="action-row">
          <button className="btn-primary" onClick={handleAnalyze} disabled={loading}>
            {loading ? "Analyzing..." : "Analyze Compliance"}
          </button>
          {result && !result._out_of_scope && (
            <button className="btn-secondary" onClick={handleDownload} disabled={downloading}>
              {downloading ? "Generating PDF..." : "Download PDF Report"}
            </button>
          )}
        </div>
        {loading && <p className="loading-text">Running full analysis — profile extraction, retrieval, reasoning (10-30s)...</p>}
        {error && <p style={{ color: "#b91c1c", marginTop: 10 }}>Error: {error}</p>}
      </div>

      {result && result._out_of_scope && (
        <div className="out-of-scope-banner">
          This request does not appear to be covered by the current compliance knowledge base.
          {result.recommendations?.[0]}
        </div>
      )}

      {result && !result._out_of_scope && (
        <>
          <div className="report-section">
            <div className="section-heading">Project Profile</div>
            <p><strong>Industry:</strong> {result.project_profile.industry}</p>
            <p><strong>AI System Type:</strong> {result.project_profile.ai_system_type}</p>
            <p><strong>Geography:</strong> {result.project_profile.geography?.join(", ")}</p>
            <p style={{ marginTop: 8 }}>
              <span className={`risk-badge ${riskClass(result.project_profile.risk_level)}`}>
                {result.project_profile.risk_level?.toUpperCase()} RISK
              </span>
            </p>
          </div>

          <div className="report-section">
            <div className="section-heading">Applicable Regulations</div>
            {result.applicable_regulations.map((r, i) => (
              <div key={i} className="reg-card">
                <strong>{r.name}</strong><br />{r.reason}
              </div>
            ))}
          </div>

          <div className="report-section">
            <div className="section-heading">Key Obligations</div>
            <ul className="bullet-list">
              {result.compliance_analysis.key_obligations.map((o, i) => <li key={i}>{o}</li>)}
            </ul>
          </div>

          <div className="report-section">
            <div className="section-heading">Risks Identified</div>
            <ul className="bullet-list">
              {result.compliance_analysis.risks_identified.map((r, i) => <li key={i}>{r}</li>)}
            </ul>
          </div>

          <div className="report-section">
            <div className="section-heading">Recommendations</div>
            <ul className="bullet-list">
              {result.recommendations.map((r, i) => <li key={i}>{r}</li>)}
            </ul>
          </div>
        </>
      )}
    </div>
  );
}
