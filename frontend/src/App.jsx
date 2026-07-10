import { useState } from "react";
import Sidebar from "./components/Sidebar";
import Dashboard from "./components/Dashboard";
import KnowledgeBase from "./components/KnowledgeBase";
import ProjectAnalysis from "./components/ProjectAnalysis";

export default function App() {
  const [activeView, setActiveView] = useState("dashboard");

  return (
    <div className="app-shell">
      <Sidebar activeView={activeView} setActiveView={setActiveView} />
      <div className="main-content">
        {activeView === "dashboard" && <Dashboard setActiveView={setActiveView} />}
        {activeView === "knowledge" && <KnowledgeBase />}
        {activeView === "project" && <ProjectAnalysis />}
      </div>
    </div>
  );
}
