const BASE_URL = "http://127.0.0.1:8000";

export async function fetchLaws() {
  const res = await fetch(`${BASE_URL}/laws`);
  return res.json();
}

export async function fetchLawSummary(documentName) {
  const res = await fetch(`${BASE_URL}/laws/${documentName}/summary`);
  return res.json();
}

export async function askAboutLaw(documentName, question) {
  const res = await fetch(`${BASE_URL}/laws/${documentName}/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  return res.json();
}

export async function analyzeProject(description) {
  const res = await fetch(`${BASE_URL}/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ project_description: description }),
  });
  if (!res.ok) throw new Error(`Server error: ${res.status}`);
  return res.json();
}

export function getPdfDownloadUrl() {
  return `${BASE_URL}/analyze/pdf`;
}

export async function downloadPdf(description) {
  const res = await fetch(`${BASE_URL}/analyze/pdf`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ project_description: description }),
  });
  if (!res.ok) throw new Error(`Server error: ${res.status}`);
  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "compliance_report.pdf";
  a.click();
  window.URL.revokeObjectURL(url);
}
