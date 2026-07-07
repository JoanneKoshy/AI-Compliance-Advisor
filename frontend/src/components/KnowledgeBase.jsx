import { useEffect, useState } from "react";
import { fetchLaws, fetchLawSummary, askAboutLaw } from "../api";

export default function KnowledgeBase() {
  const [laws, setLaws] = useState([]);
  const [selectedLaw, setSelectedLaw] = useState(null);
  const [summary, setSummary] = useState(null);
  const [loadingSummary, setLoadingSummary] = useState(false);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState(null);
  const [asking, setAsking] = useState(false);

  useEffect(() => {
    fetchLaws().then(setLaws).catch(console.error);
  }, []);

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

              <div className="section-heading">Key Clauses</div>
              <ul className="bullet-list">
                {summary.key_clauses?.map((c, i) => <li key={i}>{c}</li>)}
              </ul>

              <div className="section-heading">Key Obligations</div>
              <ul className="bullet-list">
                {summary.key_obligations?.map((o, i) => <li key={i}>{o}</li>)}
              </ul>

              {summary.penalties_or_risks?.length > 0 && (
                <>
                  <div className="section-heading">Penalties / Risks</div>
                  <ul className="bullet-list">
                    {summary.penalties_or_risks.map((p, i) => <li key={i}>{p}</li>)}
                  </ul>
                </>
              )}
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
      <p className="page-subtitle">{laws.length} regulatory documents loaded — click a tile to explore</p>
      <div className="law-grid">
        {laws.map((law) => (
          <div key={law.document_name} className="law-tile" onClick={() => openLaw(law)}>
            <div className="law-tile-name">{law.document_name.replace(/_/g, " ")}</div>
            <span className="tag tag-region">{law.country_region}</span>
            <span className="tag tag-category">{law.category}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
