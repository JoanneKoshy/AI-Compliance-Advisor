import { useEffect, useState, useCallback } from "react";
import { fetchLawSummary, askAboutLaw } from "../api";
import UploadModal from "./UploadModal";

const BASE_URL = "http://127.0.0.1:8000";

export default function KnowledgeBase() {
  const [laws, setLaws] = useState([]);
  const [filterOptions, setFilterOptions] = useState({ countries: [], industries: [], categories: [], ai_capabilities: [] });
  const [keyword, setKeyword] = useState("");
  const [country, setCountry] = useState("");
  const [industry, setIndustry] = useState("");
  const [category, setCategory] = useState("");
  const [aiCapability, setAiCapability] = useState("");
  const [loadingLaws, setLoadingLaws] = useState(true);
  const [showUpload, setShowUpload] = useState(false);

  const [selectedLaw, setSelectedLaw] = useState(null);
  const [summary, setSummary] = useState(null);
  const [loadingSummary, setLoadingSummary] = useState(false);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState(null);
  const [asking, setAsking] = useState(false);

  useEffect(() => {
    fetch(`${BASE_URL}/laws/filter-options`).then(r => r.json()).then(setFilterOptions).catch(console.error);
  }, []);

  const loadLaws = useCallback(() => {
    setLoadingLaws(true);
    const params = new URLSearchParams();
    if (keyword) params.append("keyword", keyword);
    if (country) params.append("country", country);
    if (industry) params.append("industry", industry);
    if (category) params.append("category", category);
    if (aiCapability) params.append("ai_capability", aiCapability);

    fetch(`${BASE_URL}/laws?${params.toString()}`)
      .then(r => r.json())
      .then(setLaws)
      .catch(console.error)
      .finally(() => setLoadingLaws(false));
  }, [keyword, country, industry, category, aiCapability]);

  useEffect(() => {
    const timeout = setTimeout(loadLaws, 300);
    return () => clearTimeout(timeout);
  }, [loadLaws]);

  function refreshAfterUpload() {
    loadLaws();
    fetch(`${BASE_URL}/laws/filter-options`).then(r => r.json()).then(setFilterOptions).catch(console.error);
  }

  async function openLaw(law) {
    setSelectedLaw(law);
    setSummary(null);
    setAnswer(null);
    setLoadingSummary(true);
    try {
      const data = await fetchLawSummary(law.document_name);
      setSummary(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoadingSummary(false);
    }
  }

  async function handleAsk() {
    if (!question.trim()) return;
    setAsking(true);
    setAnswer(null);
    try {
      const data = await askAboutLaw(selectedLaw.document_name, question);
      setAnswer(data);
    } catch (e) {
      setAnswer({ answer: "Something went wrong: " + e.message, answer_found_in_document: false });
    } finally {
      setAsking(false);
    }
  }

  function clearFilters() {
    setKeyword(""); setCountry(""); setIndustry(""); setCategory(""); setAiCapability("");
  }

  if (selectedLaw) {
    return (
      <div>
        <span className="back-link" onClick={() => setSelectedLaw(null)}>← Back to Knowledge Base</span>
        <h1 className="page-title">{selectedLaw.document_name.replace(/_/g, " ")}</h1>
        <div>
          <span className="tag tag-region">{selectedLaw.country_region}</span>
          <span className="tag tag-category">{selectedLaw.category}</span>
        </div>

        <div className="detail-panel">
          {loadingSummary && <p className="loading-text">Loading summary...</p>}

          {summary && (
            <>
              <div className="section-heading">Overview</div>
              <p style={{ fontSize: 14, lineHeight: 1.6 }}>{summary.overview}</p>

              {summary.ai_capabilities?.length > 0 && (
                <div style={{ marginBottom: 10 }}>
                  {summary.ai_capabilities.map((c, i) => (
                    <span key={i} className="tag tag-category" style={{ textTransform: "capitalize" }}>{c}</span>
                  ))}
                </div>
              )}

              <div className="section-heading">Articles</div>
              <ul className="bullet-list">
                {summary.articles?.map((c, i) => <li key={i}>{c}</li>)}
              </ul>

              <div className="section-heading">Key Obligations</div>
              <ul className="bullet-list">
                {summary.key_obligations?.map((o, i) => <li key={i}>{o}</li>)}
              </ul>

              <div className="section-heading">Risk Categories</div>
              <ul className="bullet-list">
                {summary.risk_categories?.map((r, i) => <li key={i}>{r}</li>)}
              </ul>

              {summary.penalties?.length > 0 && (
                <>
                  <div className="section-heading">Penalties</div>
                  <ul className="bullet-list">
                    {summary.penalties.map((p, i) => <li key={i}>{p}</li>)}
                  </ul>
                </>
              )}

              <div className="section-heading">Related Regulations</div>
              {summary.related_regulations?.length > 0 ? (
                summary.related_regulations.map((r, i) => (
                  <span key={i} className="related-reg-item">{r.document_name.replace(/_/g, " ")} — {r.reason}</span>
                ))
              ) : (
                <p style={{ fontSize: 13.5, color: "#6b6f80" }}>No related regulations found.</p>
              )}

              <div className="section-heading">Official Source</div>
              <div className="source-box">
                <strong>Issuing Authority:</strong> {summary.official_source?.authority || "N/A"}
                <br />
                {summary.official_source?.note}
              </div>
            </>
          )}

          <div className="ask-box">
            <div className="section-heading">Ask a question about this law</div>
            <div className="ask-input-row">
              <input
                type="text"
                placeholder="e.g. What are the penalties for non-compliance?"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleAsk()}
              />
              <button className="btn-primary" onClick={handleAsk} disabled={asking}>
                {asking ? "Asking..." : "Ask"}
              </button>
            </div>

            {answer && (
              <div className={`answer-box ${!answer.answer_found_in_document ? "not-found" : ""}`}>
                {answer.answer}
              </div>
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div>
      <h1 className="page-title">Knowledge Base</h1>
      <p className="page-subtitle">Search and browse the regulatory knowledge base</p>

      <button className="upload-btn" onClick={() => setShowUpload(true)}>+ Add New Regulation</button>

      <div className="filter-bar">
        <input
          type="text"
          placeholder="Search by keyword, authority, industry..."
          value={keyword}
          onChange={(e) => setKeyword(e.target.value)}
        />
        <select value={country} onChange={(e) => setCountry(e.target.value)}>
          <option value="">All Countries</option>
          {filterOptions.countries.map(c => <option key={c} value={c}>{c}</option>)}
        </select>
        <select value={industry} onChange={(e) => setIndustry(e.target.value)}>
          <option value="">All Industries</option>
          {filterOptions.industries.map(i => <option key={i} value={i}>{i}</option>)}
        </select>
        <select value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">All Topics</option>
          {filterOptions.categories.map(c => <option key={c} value={c}>{c}</option>)}
        </select>
        <select value={aiCapability} onChange={(e) => setAiCapability(e.target.value)}>
          <option value="">All AI Capabilities</option>
          {filterOptions.ai_capabilities.map(c => <option key={c} value={c} style={{ textTransform: "capitalize" }}>{c}</option>)}
        </select>
        {(keyword || country || industry || category || aiCapability) && (
          <button className="btn-secondary" onClick={clearFilters} style={{ marginTop: 0 }}>Clear</button>
        )}
      </div>

      {loadingLaws && <p className="loading-text">Loading...</p>}
      {!loadingLaws && laws.length === 0 && <p className="no-results">No regulations match your search.</p>}

      <div className="law-grid">
        {laws.map((law) => (
          <div key={law.document_name} className="law-tile" onClick={() => openLaw(law)}>
            <div className="law-tile-name">{law.document_name.replace(/_/g, " ")}</div>
            <span className="tag tag-region">{law.country_region}</span>
            <span className="tag tag-category">{law.category}</span>
          </div>
        ))}
      </div>

      {showUpload && (
        <UploadModal onClose={() => setShowUpload(false)} onSuccess={refreshAfterUpload} />
      )}
    </div>
  );
}
