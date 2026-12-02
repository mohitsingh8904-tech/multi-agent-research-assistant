# 🤖 Multi-Agent Research Assistant

**B.Tech Final Year Project** — An AI-powered, multi-agent research system that autonomously searches, analyzes, fact-checks, and synthesizes academic and web information into professional research reports.

---

## 📖 Project Overview

The Multi-Agent Research Assistant demonstrates a real-world application of:
- **Multi-Agent AI Systems** with specialized, coordinated agents
- **Retrieval-Augmented Generation (RAG)** for grounded, factual responses
- **Automated Fact-Checking** with evidence-based claim verification
- **Conflict Detection** between contradicting sources
- **Full-Stack Development** with FastAPI + Next.js

---

## ✨ Features

| Feature | Description |
|---|---|
| 🧠 Multi-Agent Pipeline | 9 specialized AI agents working in coordination |
| 🌐 Web Research | Real web search via Brave/Tavily/Serper APIs |
| 📚 Academic Search | Semantic Scholar, OpenAlex, arXiv, Crossref |
| 📰 News Research | Current news retrieval with time-sensitivity labels |
| ✅ Fact Checking | Evidence-based claim verification (not LLM hallucination) |
| ⚔️ Conflict Detection | Automatic detection of contradicting sources |
| 🔍 RAG Pipeline | Document chunking, embedding, vector search |
| 📊 Data Analysis | Heuristic statistical analysis of numerical claims |
| 📑 Report Generation | Professional PDF + DOCX download |
| 🎭 Demo Mode | Opt-in, clearly labeled simulated results |
| 🔐 JWT Auth | Secure authentication with bcrypt passwords |
| 📡 Real-time UI | Live agent status updates with polling |

---

## 🏗️ Architecture

```
USER QUESTION
      │
      ▼
┌─────────────────┐
│  ORCHESTRATOR   │ ← Analyzes query, creates plan, selects agents
└────────┬────────┘
         │
    ┌────┴────────────────────────┐
    │            │                │
    ▼            ▼                ▼
┌───────┐  ┌──────────┐  ┌──────────┐
│  WEB  │  │ ACADEMIC │  │  NEWS    │
│SEARCH │  │ SEARCH   │  │ SEARCH   │  ← Concurrent execution
└───────┘  └──────────┘  └──────────┘
    │            │                │
    └────────────┴────────────────┘
                 │
                 ▼
         ┌──────────────┐
         │ DATA ANALYSIS│ ← Numerical analysis
         └──────┬───────┘
                │
                ▼
         ┌──────────────┐
         │ RAG RETRIEVAL│ ← Chunk, embed, retrieve
         └──────┬───────┘
                │
                ▼
         ┌──────────────┐
         │ FACT CHECKER │ ← Evidence-based verification
         └──────┬───────┘
                │
                ▼
         ┌──────────────┐
         │ SYNTHESIZER  │ ← Combine + conflict detection
         └──────┬───────┘
                │
                ▼
         ┌──────────────┐
         │REPORT WRITER │ ← Generate final report
         └──────┬───────┘
                │
                ▼
         CITED RESEARCH REPORT (PDF/DOCX)
```

---

## 🛠️ Technology Stack

### Backend
| Component | Technology |
|---|---|
| Framework | FastAPI + Uvicorn |
| Agent Orchestration | LangGraph (with sequential fallback) |
| LLM | Google Gemini 1.5 Flash / Ollama |
| Database | PostgreSQL + pgvector (SQLite fallback) |
| Vector Store | ChromaDB (in-memory fallback) |
| Search | Brave Search / Tavily / Serper |
| Academic | Semantic Scholar + OpenAlex + arXiv + Crossref |
| Reports | ReportLab (PDF) + python-docx (DOCX) |
| Auth | JWT + bcrypt |

### Frontend
| Component | Technology |
|---|---|
| Framework | Next.js 14 + TypeScript |
| Styling | Tailwind CSS |
| Charts | Recharts |
| State | React Hooks |
| API Client | Custom typed fetch wrapper |

---

## 📁 Project Structure

```
multi-agent-research-assistant/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app entry point
│   │   ├── config.py            # Settings (pydantic-settings)
│   │   ├── agents/              # Specialized AI agents
│   │   │   ├── orchestrator.py
│   │   │   ├── web_research.py
│   │   │   ├── academic_research.py
│   │   │   ├── news_research.py
│   │   │   ├── data_analysis.py
│   │   │   ├── fact_checker.py
│   │   │   ├── synthesizer.py
│   │   │   └── report_writer.py
│   │   ├── graph/               # LangGraph workflow
│   │   │   ├── state.py
│   │   │   ├── nodes.py
│   │   │   └── workflow.py
│   │   ├── rag/                 # RAG pipeline
│   │   │   ├── chunker.py
│   │   │   ├── embeddings.py
│   │   │   ├── vector_store.py
│   │   │   └── retriever.py
│   │   ├── llm/                 # LLM providers
│   │   │   ├── base.py
│   │   │   ├── gemini.py
│   │   │   └── ollama.py
│   │   ├── search/              # Search providers
│   │   │   ├── base.py
│   │   │   ├── brave.py
│   │   │   ├── tavily.py
│   │   │   └── serper.py
│   │   ├── academic/            # Academic APIs
│   │   │   ├── semantic_scholar.py
│   │   │   ├── openalex.py
│   │   │   ├── arxiv.py
│   │   │   └── crossref.py
│   │   ├── database/            # Data access layer
│   │   ├── services/            # Business logic
│   │   ├── api/                 # REST endpoints
│   │   └── utils/               # Utilities + demo data
│   └── tests/
└── frontend/
    └── src/
        ├── app/                 # Next.js App Router pages
        └── lib/                 # API client
```

---

## 🚀 Quick Start (Live Research Mode)

### Prerequisites
- Python 3.10+
- Node.js 18+
- pip

### 1. Install Backend Dependencies

```bash
cd multi-agent-research-assistant/backend
pip install -r requirements.txt
```

### 2. Configure Environment

Live research is the default. Copy `.env.example` to `backend/.env`, keep `DEMO_MODE=false`, and configure valid LLM and web-search API keys. Academic indexes can run without a Semantic Scholar key, although providers may enforce their own rate limits. Never commit provider credentials.

```env
DEMO_MODE=false
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key
SEARCH_PROVIDER=tavily
TAVILY_API_KEY=your_tavily_api_key
NEWS_API_KEY=your_newsapi_key
SQLITE_URL=sqlite+aiosqlite:///./research_assistant.db
```

### 3. Create your account

Start the frontend and choose **Create account** on the sign-in page. The seed command creates simulated sample research and is not required for live runs.

### 4. Start Backend

```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend runs at: http://localhost:8000
API docs at: http://localhost:8000/docs

### 5. Install and Start Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at: http://localhost:3000

### 6. Login

Create a personal account from the sign-in page. Avoid the seed account if you do not want the sample demo projects.

---

## ⚙️ Environment Configuration

### Live Provider Configuration

Edit `backend/.env`:

```env
# Enable live mode
DEMO_MODE=false

# Gemini LLM (get key at https://makersuite.google.com/)
GEMINI_API_KEY=your_gemini_key_here

# Brave Search (get key at https://api.search.brave.com/)
BRAVE_API_KEY=your_brave_key_here

# Academic APIs (optional - have free tiers)
SEMANTIC_SCHOLAR_API_KEY=optional
OPENALEX_EMAIL=your@email.com

# PostgreSQL (optional - SQLite used by default)
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/research_assistant
```

---

## 🐳 Docker Setup

```bash
# Create .env from example
cp .env.example .env
# Edit .env with your API keys

# Start all services
docker-compose up -d

# Run seed data
docker-compose exec backend python -m app.seed
```

Services:
- Frontend: http://localhost:3000
- Backend: http://localhost:8000
- API Docs: http://localhost:8000/docs
- PostgreSQL: localhost:5432
- Redis: localhost:6379

---

## 🧪 Running Tests

```bash
cd backend
pytest tests/ -v
```

Tests cover:
- Authentication (JWT, password hashing)
- Text chunking
- Embedding generation
- Vector store operations
- All 7 specialized agents (demo mode)
- Conflict detection
- Full workflow integration
- Report generation

---

## 🎭 Demo Mode

Demo mode allows a full demonstration without any API keys:

```env
DEMO_MODE=true
```

In demo mode:
- Returns realistic but clearly labeled simulated research data
- All sources are marked `[DEMO DATA]`
- The UI shows a yellow banner: "⚠️ Demo Mode — Results are simulated"
- Complete workflow runs with all agents

**Example demo query**: "How does Artificial Intelligence affect software developer productivity?"

---

## 📊 API Documentation

FastAPI automatic documentation available at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Key Endpoints

```
POST /api/auth/register    Register new user
POST /api/auth/login       Login (returns JWT)
GET  /api/auth/me          Get current user

POST /api/research         Create + start research
GET  /api/research         List all research projects
GET  /api/research/{id}    Get full project details
DELETE /api/research/{id}  Delete project

GET  /api/research/{id}/report       Get report data
GET  /api/research/{id}/report/pdf   Download PDF
GET  /api/research/{id}/report/docx  Download DOCX

GET  /api/health           Service health check
```

---

## 🔒 Security Features

- **JWT Authentication** with expiry
- **bcrypt Password Hashing**
- **SQL Injection Protection** via SQLAlchemy ORM
- **Prompt Injection Protection** — web content treated as untrusted data
- **CORS Configuration** with allowlist
- **API Key Protection** — keys never exposed to frontend
- **Input Validation** via Pydantic

---

## ⚠️ Known Limitations

1. Real-time updates use polling (3s interval) — WebSocket upgrade available as future work
2. Concurrent agent execution merges state sequentially (LangGraph limitation workaround)
3. Embedding fallback uses deterministic hashing (not semantic similarity)
4. Source credibility scores are heuristic estimates only
5. Without API keys, demo mode returns static data

---

## 🔮 Future Improvements

1. WebSocket for real-time agent status streaming
2. User-uploaded document support (PDF/Word ingestion)
3. Multi-language research support
4. Citation graph visualization
5. Research comparison across multiple queries
6. Fine-tuned credibility scoring model
7. Export to LaTeX format
8. Collaborative research sessions

---

## 📄 License

MIT License — Free to use for academic and educational purposes.

---

*Built with ❤️ as a B.Tech Final Year Project*
