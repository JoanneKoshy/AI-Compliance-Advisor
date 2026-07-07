# Architecture

## Overview

AI Compliance Advisor is a full-stack application that analyzes software and AI projects against regulatory frameworks (GDPR, EU AI Act, CCPA, HIPAA, PCI DSS) using a hybrid RAG pipeline and rule-based applicability matching.

```
┌─────────────┐     ┌──────────────────────────────────────────────────┐
│  Next.js    │     │              FastAPI Backend                      │
│  Frontend   │────▶│  routes → core engines → rag → reports           │
└─────────────┘     └──────────────────────────────────────────────────┘
                              │
                    ┌─────────┴─────────┐
                    ▼                   ▼
              Chroma (vector)     BM25 (keyword)
                    └─────────┬─────────┘
                              ▼
                    raw_documents/
```

## Request Flow: POST /analyze-project

1. **Profile Extraction** (`core/profile_extractor.py`)
   - Parses project description and infers regions, AI usage, and personal data handling.

2. **Applicability Engine** (`core/applicability_engine.py`)
   - Matches project profile against regulation rules in `models/rules.py`.
   - Returns scored list of applicable regulations with rationale.

3. **Hybrid Retrieval** (`rag/hybrid_retriever.py`)
   - Combines vector search (Chroma + OpenAI embeddings) and BM25 keyword search.
   - Applies metadata filters by regulation ID and region.

4. **Reasoning Engine** (`core/reasoning_engine.py`)
   - Uses OpenAI to synthesize an executive summary over retrieved evidence.
   - Falls back to heuristic summary when no API key is configured.

5. **Advisor** (`core/advisor.py`)
   - Generates prioritized recommendations with action items per regulation.

6. **PDF Report** (`reports/pdf_generator.py`)
   - Builds a downloadable compliance report via ReportLab.

## RAG Pipeline

| Module | Responsibility |
|--------|----------------|
| `rag/ingest.py` | Load docs from `data/raw_documents/`, chunk, index |
| `rag/vector_store.py` | Chroma persistent collection |
| `rag/keyword_search.py` | BM25 in-memory index |
| `rag/hybrid_retriever.py` | Weighted fusion of vector + keyword scores |
| `rag/metadata_filter.py` | Filter by regulation/region |

### Ingestion

```
POST /api/v1/documents/upload  →  save to raw_documents/
POST /api/v1/documents/ingest  →  chunk + embed + index
```

## Data Directories

```
backend/data/
├── raw_documents/   # Source regulatory text (txt, md, pdf)
├── metadata/        # CSV/XLSX regulation metadata
└── processed/       # Chroma DB, generated PDF reports
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| POST | `/api/v1/analyze-project` | Run full compliance analysis |
| POST | `/api/v1/documents/upload` | Upload regulatory document |
| POST | `/api/v1/documents/ingest` | Re-index all documents |
| GET | `/api/v1/report/{id}` | Fetch report JSON |
| GET | `/api/v1/report/{id}/pdf` | Download PDF report |

## Configuration

Environment variables (see `backend/.env.example`):

- `OPENAI_API_KEY` — enables LLM reasoning and vector embeddings
- `OPENAI_MODEL` — chat model (default: gpt-4o-mini)
- `EMBEDDING_MODEL` — embedding model (default: text-embedding-3-small)
- `CORS_ORIGINS` — allowed frontend origins

## Frontend

Next.js App Router with three pages:

- `/` — project input form
- `/dashboard` — session overview of analyzed projects
- `/report/[id]` — full compliance report view

## Extension Points

- Add regulations in `models/rules.py` and recommendation templates in `core/advisor.py`
- Drop new documents into `data/raw_documents/` and call ingest
- Swap Chroma for FAISS by updating `rag/vector_store.py`
- Persist reports to a database instead of in-memory store in `routes_project.py`
