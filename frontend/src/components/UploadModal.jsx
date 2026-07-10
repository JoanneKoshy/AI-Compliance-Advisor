import { useState } from "react";
import { uploadDocument } from "../api";

export default function UploadModal({ onClose, onSuccess }) {
  const [file, setFile] = useState(null);
  const [documentName, setDocumentName] = useState("");
  const [countryRegion, setCountryRegion] = useState("");
  const [authority, setAuthority] = useState("");
  const [category, setCategory] = useState("");
  const [industry, setIndustry] = useState("");
  const [year, setYear] = useState("");
  const [uploading, setUploading] = useState(false);
  const [status, setStatus] = useState(null);

  async function handleSubmit() {
    if (!file || !documentName || !countryRegion || !authority || !category || !industry || !year) {
      setStatus({ type: "error", message: "Please fill in all fields and select a PDF file." });
      return;
    }
    setUploading(true);
    setStatus(null);
    try {
      const result = await uploadDocument(file, {
        documentName, countryRegion, authority, category, industry, year,
      });
      if (result.success) {
        setStatus({ type: "success", message: `${result.message} (${result.chunks_created} chunks created)` });
        setTimeout(() => {
          onSuccess();
          onClose();
        }, 1500);
      } else {
        setStatus({ type: "error", message: result.message });
      }
    } catch (e) {
      setStatus({ type: "error", message: "Upload failed: " + e.message });
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-box" onClick={(e) => e.stopPropagation()}>
        <div className="modal-title">Add New Regulation</div>

        <div className="form-row">
          <label>PDF File</label>
          <input type="file" accept="application/pdf" onChange={(e) => setFile(e.target.files[0])} />
        </div>

        <div className="form-row">
          <label>Document Name</label>
          <input type="text" placeholder="e.g. LGPD Brazil" value={documentName} onChange={(e) => setDocumentName(e.target.value)} />
        </div>

        <div className="form-row">
          <label>Country / Region</label>
          <input type="text" placeholder="e.g. Brazil" value={countryRegion} onChange={(e) => setCountryRegion(e.target.value)} />
        </div>

        <div className="form-row">
          <label>Authority</label>
          <input type="text" placeholder="e.g. ANPD" value={authority} onChange={(e) => setAuthority(e.target.value)} />
        </div>

        <div className="form-row">
          <label>Category</label>
          <input type="text" placeholder="e.g. Privacy Law" value={category} onChange={(e) => setCategory(e.target.value)} />
        </div>

        <div className="form-row">
          <label>Industry</label>
          <input type="text" placeholder="e.g. All" value={industry} onChange={(e) => setIndustry(e.target.value)} />
        </div>

        <div className="form-row">
          <label>Year</label>
          <input type="number" placeholder="e.g. 2018" value={year} onChange={(e) => setYear(e.target.value)} />
        </div>

        {status && (
          <div className={`upload-status ${status.type}`}>{status.message}</div>
        )}

        <div className="modal-actions">
          <button className="btn-primary" onClick={handleSubmit} disabled={uploading}>
            {uploading ? "Uploading & Ingesting..." : "Upload"}
          </button>
          <button className="btn-secondary" onClick={onClose} style={{ marginTop: 0 }}>Cancel</button>
        </div>
      </div>
    </div>
  );
}
