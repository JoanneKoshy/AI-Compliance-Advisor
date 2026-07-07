<div align="center">

# AI Compliance Advisor

**AI-powered compliance analysis for AI/tech projects.**

Describe your project in plain English and get a structured compliance report checked against a knowledge base of global regulations — GDPR, EU AI Act, India DPDP, NIST AI RMF, and more.

<sub>FastAPI · ChromaDB · Azure OpenAI · React (Vite) · Hybrid RAG</sub>

</div>

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Getting Started](#getting-started)
  - [Backend Setup](#backend-setup)
  - [Frontend Setup](#frontend-setup)
- [API Reference](#api-reference)
- [Project Structure](#project-structure)
- [Design Notes](#design-notes)
- [Known Limitations & Roadmap](#known-limitations--roadmap)

---

## Overview

AI Compliance Advisor takes a natural-language description of an AI or tech project, understands what it does and where it operates, then reasons about which regulations apply and what obligations, risks, and gaps you need to address. The result is a structured, source-grounded compliance report — available as JSON in an executive dashboard or as a downloadable PDF.

The system is built to be **trustworthy by design**: every claim is grounded in retrieved regulatory text, and the pipeline refuses to answer rather than hallucinate when relevant sources aren't found.

---

## Features

- **Plain-English input** — no forms or checklists; just describe the project.
- **Automatic jurisdiction & category detection** — a rule-based applicability engine maps your project to the regulations that actually apply.
- **Hybrid legal RAG** — dense vector search + BM25 keyword search + metadata filtering for precise retrieval.
- **Source-grounded reasoning** — obligations, risks, and gaps derived only from retrieved regulatory excerpts.
- **Actionable recommendations** — concrete next steps, not just problem statements.
- **PDF reports & audit trail** — export a shareable report; every analysis is logged for traceability.
- **Per-law knowledge base** — browse ingested laws, read AI-generated summaries, and ask scoped questions.

---

## Architecture

```
User Input (project description)
        │
        ▼
AI Project Understanding Engine ........ LLM — extracts a structured project profile
        │
        ▼
Compliance Rules + Applicability Engine  rule-based jurisdiction / category matching
        │
        ▼
Hybrid Legal RAG ....................... vector search + BM25 keyword search + metadata filtering
        │
        ▼
Compliance Reasoning Engine ............ LLM — obligations, risks, gaps
        │
        ▼
Compliance Advisor ..................... LLM — actionable recommendations
        │
        ▼
Executive Dashboard (React)  +  PDF Report  +  Audit Trail
```

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Backend** | FastAPI, ChromaDB, `rank-bm25` |
| **AI / LLM** | Azure OpenAI — `gpt-4o-mini` (chat) + `text-embedding-3-large` (embeddings) |
| **Frontend** | React (Vite), plain CSS |
| **Reports** | Server-side PDF generation |

---

## Prerequisites

- **Python** 3.11+ (tested on 3.13)
- **Node.js** 20.19+ *(or use the pinned Vite 5 setup below if you're on an older Node 20.x)*
- **Azure OpenAI** resource with two deployments:
  - an embedding model (e.g. `text-embedding-3-large`)
  - a chat model (e.g. `gpt-4o-mini`)

---

## Getting Started

### Backend Setup

**1. Create and activate a virtual environment**

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate
```

**2. Install dependencies**

```bash
pip install -r requirements.txt
```

**3. Configure environment variables**

Copy `.env.example` to `.env` in the `backend/` folder and fill in your real Azure OpenAI values:

```env
AZURE_OPENAI_ENDPOINT=https://YOUR-RESOURCE-NAME.openai.azure.com/
AZURE_OPENAI_API_KEY=your-api-key-here
AZURE_OPENAI_API_VERSION=2024-12-01-preview
AZURE_EMBEDDING_DEPLOYMENT=your-embedding-deployment-name
AZURE_CHAT_DEPLOYMENT=your-chat-deployment-name
```

> **Windows / PowerShell users:** editing `.env` with `Set-Content -Encoding utf8` can add an invisible BOM that breaks config loading. If values load as empty, rewrite the file without a BOM:
> ```powershell
> [System.IO.File]::WriteAllText("$PWD\.env", $content, (New-Object System.Text.UTF8Encoding $false))
> ```

**4. Add your source documents**

Place regulation PDFs in `backend/data/raw_documents/{folder}/{filename}`, matching the `Folder` and `Filename` columns in `backend/data/metadata/legal_documents_metadata.csv` exactly.

**5. Build the vector store** *(run once, or whenever documents change)*

```bash
python -m app.rag.ingest
```

This chunks each document, embeds it via Azure OpenAI, and stores it in a local ChromaDB instance at `backend/data/processed/chroma_db/`. Expect a few minutes depending on document volume.

**6. Start the API server**

```bash
uvicorn app.main:app --reload --port 8000
```

| | URL |
|---|---|
| Health check | `http://127.0.0.1:8000/health` |
| Swagger UI (API docs) | `http://127.0.0.1:8000/docs` |

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open the URL shown in the terminal (typically `http://localhost:5173`).

> **Backend URL:** the frontend expects the backend at `http://127.0.0.1:8000` (hardcoded in `src/api.js`). Update it there if your backend runs elsewhere.

> **Node version:** this project deliberately pins `vite@5.4.10` and `@vitejs/plugin-react@4.3.2`. Newer Vite majors require Node 20.19+/22.12+ and can fail to install native bindings on older Node 20.x. If `npm install` pulls newer versions, check `package.json` and reinstall the pinned versions.

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Health check |
| `GET` | `/laws` | List all ingested regulatory documents with metadata |
| `GET` | `/laws/{document_name}/summary` | LLM-generated summary of one law (key clauses, obligations, penalties) |
| `POST` | `/laws/{document_name}/ask` | Ask a question scoped to one specific law |
| `POST` | `/analyze` | Full compliance pipeline — returns structured JSON analysis |
| `POST` | `/analyze/pdf` | Same as above, returns a downloadable PDF report |

**Example — `POST /analyze` request body**

```json
{
  "project_description": "We are building an AI-powered hiring tool that screens resumes for a company operating in Germany and India."
}
```

---

## Project Structure

```
ai-compliance-advisor/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app + routes
│   │   ├── config.py                  # Settings (env vars, paths)
│   │   ├── core/
│   │   │   ├── profile_extractor.py   # AI Project Understanding Engine
│   │   │   ├── reasoning_engine.py    # Compliance Reasoning Engine
│   │   │   ├── advisor.py             # Compliance Advisor
│   │   │   ├── pipeline.py            # Orchestrates the full flow
│   │   │   └── knowledge_base.py      # Law summaries + scoped Q&A
│   │   ├── models/
│   │   │   ├── schemas.py             # Pydantic models
│   │   │   └── rules.py               # Rules + Applicability Engine
│   │   ├── rag/
│   │   │   ├── ingest.py              # Document ingestion pipeline
│   │   │   ├── retriever.py           # Vector-only retrieval
│   │   │   └── hybrid_retriever.py    # Vector + BM25 + metadata hybrid retrieval
│   │   ├── reports/
│   │   │   └── pdf_generator.py       # PDF report generation
│   │   └── utils/
│   │       └── audit_trail.py         # Logs every analysis request
│   ├── data/
│   │   ├── raw_documents/             # Source regulation PDFs
│   │   ├── metadata/                  # legal_documents_metadata.csv
│   │   └── processed/                 # ChromaDB store + audit log + generated reports
│   └── requirements.txt
│
└── frontend/
    ├── src/
    │   ├── App.jsx
    │   ├── api.js                     # All backend API calls
    │   ├── index.css
    │   └── components/
    │       ├── Sidebar.jsx
    │       ├── KnowledgeBase.jsx      # Law tiles + summary + scoped Q&A
    │       └── ProjectAnalysis.jsx    # Project input + compliance report view
    └── package.json
```

---

## Design Notes

- **Hybrid RAG** — combines dense vector similarity (Azure embeddings via ChromaDB) with sparse keyword matching (BM25 via `rank-bm25`), normalized and weighted (default **60% vector / 40% keyword**). Metadata filters (jurisdiction, category) narrow the candidate pool before scoring.
- **Anti-hallucination guardrails** — the reasoning engine is instructed to use only retrieved excerpts and never fall back on general training knowledge. If retrieval relevance is below threshold, or no applicable regulations are found, the pipeline returns an explicit *"out of scope"* result instead of fabricating an answer.
- **Audit trail** — every `/analyze` call is logged (timestamp, input, risk level, regulations matched, sources used) to `backend/data/processed/audit_log.jsonl`.

---

## Known Limitations & Roadmap

- [ ] Retrieval ranks all applicable regions independently and merges results; coverage can be uneven if one jurisdiction's documents dominate similarity scores.
- [ ] `edpb_guidelines` documents are not yet ingested (folder present, source PDFs pending).
- [ ] No authentication / multi-user support yet — single-instance local deployment only.
- [ ] Law summaries are cached in-memory only (reset on server restart).
