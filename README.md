# AI Compliance Advisor

Regulatory compliance analysis for AI and software projects. Identifies applicable regulations (GDPR, EU AI Act, CCPA, HIPAA, PCI DSS), retrieves relevant regulatory evidence via hybrid RAG, and produces actionable recommendations with PDF reports.

## Project Structure

```
├── backend/          # FastAPI API + RAG pipeline
├── frontend/         # Next.js web UI
├── docs/             # Architecture documentation
└── README.md
```

## Quick Start

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
cp .env.example .env         # add OPENAI_API_KEY (optional)
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000

### Docker

```bash
cd backend
docker build -t compliance-advisor .
docker run -p 8000:8000 -e OPENAI_API_KEY=sk-... compliance-advisor
```

## Usage

1. **Add regulatory documents** — place `.txt`, `.md`, or `.pdf` files in `backend/data/raw_documents/` (e.g. `gdpr.txt`, `eu_ai_act.md`).
2. **Ingest documents** — `POST http://localhost:8000/api/v1/documents/ingest`
3. **Analyze a project** — use the web form at http://localhost:3000 or:

```bash
curl -X POST http://localhost:8000/api/v1/analyze-project \
  -H "Content-Type: application/json" \
  -d '{
    "name": "HealthBot",
    "description": "AI chatbot collecting patient data for EU users",
    "uses_ai": true,
    "processes_personal_data": true,
    "regions": ["EU"]
  }'
```

4. **View report** — navigate to `/report/{id}` or download PDF at `/api/v1/report/{id}/pdf`.

## Tests

```bash
cd backend
pytest
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | — | Enables LLM reasoning and embeddings |
| `OPENAI_MODEL` | gpt-4o-mini | Chat model for summaries |
| `EMBEDDING_MODEL` | text-embedding-3-small | Embedding model |
| `DEBUG` | false | Verbose logging |
| `CORS_ORIGINS` | localhost:3000 | Allowed frontend origins |

Without `OPENAI_API_KEY`, the system still runs using keyword heuristics and BM25 search.

## License

MIT
