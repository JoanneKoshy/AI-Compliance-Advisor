import { useState } from "react";
import Sidebar from "./components/Sidebar";
import KnowledgeBase from "./components/KnowledgeBase";
import ProjectAnalysis from "./components/ProjectAnalysis";

export default function App() {
  const [activeView, setActiveView] = useState("knowledge");

  return (
    <div className="app-shell">
      <Sidebar activeView={activeView} setActiveView={setActiveView} />
      <div className="main-content">
        {activeView === "knowledge" ? <KnowledgeBase /> : <ProjectAnalysis />}
      </div>
    </div>
  );
}
