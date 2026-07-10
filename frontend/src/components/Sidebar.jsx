export default function Sidebar({ activeView, setActiveView }) {
  return (
    <div className="sidebar">
      <div className="sidebar-header">AI Compliance Advisor</div>
      <div className="sidebar-nav">
        <div
          className={`sidebar-nav-item ${activeView === "dashboard" ? "active" : ""}`}
          onClick={() => setActiveView("dashboard")}
        >
          📊 Dashboard
        </div>
        <div
          className={`sidebar-nav-item ${activeView === "knowledge" ? "active" : ""}`}
          onClick={() => setActiveView("knowledge")}
        >
          📚 Knowledge Base
        </div>
        <div
          className={`sidebar-nav-item ${activeView === "project" ? "active" : ""}`}
          onClick={() => setActiveView("project")}
        >
          🧭 Project Analysis
        </div>
      </div>
    </div>
  );
}
