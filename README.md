# 🧠 Enterprise RAG — Production-Ready Document AI

> Upload PDFs. Ask questions in natural language. Get grounded answers with source references.

A full-stack, Dockerized, JWT-secured Retrieval-Augmented Generation (RAG) system built with **FastAPI** + **React** + **pgvector**.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      Docker Compose                     │
│  ┌──────────┐   ┌──────────────┐   ┌───────────────┐  │
│  │  React   │──▶│   FastAPI    │──▶│  PostgreSQL   │  │
│  │ (Vite)   │   │  + pgvector  │   │  + pgvector   │  │
│  │          │◀──│  services    │   │   extension   │  │
│  └──────────┘   └──────────────┘   └───────────────┘  │
│    Nginx-served   JWT auth, RBAC      HNSW ANN index   │
└─────────────────────────────────────────────────────────┘
```

| Layer | Technology |
|---|---|
| Frontend | React 18 + Vite + React Router v6 |
| Backend | FastAPI + Uvicorn |
| Database | PostgreSQL 15 + pgvector |
| ORM/Migrations | SQLAlchemy 2.0 + Alembic |
| Embeddings | `sentence-transformers` (local) or OpenAI |
| Auth | JWT (python-jose) + bcrypt |
| LLM | OpenAI GPT-3.5/4 or local fallback |
| Container | Docker Compose |

---

## 🚀 Quick Start (5 minutes)

### Prerequisites
- Docker Desktop installed and running
- Git

### 1. Clone and configure
```bash
git clone <your-repo-url>
cd enterprise-rag
cp .env.example .env
# Edit .env — minimum: set OPENAI_API_KEY if you want LLM generation
```

### 2. Start everything
```bash
docker compose up --build -d
```

### 3. Verify services
```bash
docker compose ps          # All 3 services: postgres, backend, frontend
curl http://localhost:8000/health   # → {"status": "healthy"}
```

### 4. Open the app
- **Frontend**: http://localhost:5173
- **API Docs**: http://localhost:8000/docs (Swagger UI)
- **ReDoc**: http://localhost:8000/redoc

---

## 📁 Project Structure

```
enterprise-rag/
├── backend/
│   ├── app/
│   │   ├── api/              # Route handlers (auth, documents, query, admin)
│   │   ├── core/             # Config, security, logging, dependencies
│   │   ├── db/               # Engine, session, declarative base
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── services/         # Business logic
│   │   │   ├── chunking.py   # PDF text extraction + sliding-window chunker
│   │   │   ├── embedding.py  # sentence-transformers / OpenAI embeddings
│   │   │   ├── vector_store.py  # pgvector store + similarity search
│   │   │   └── rag.py        # Full RAG pipeline orchestration
│   │   └── main.py           # FastAPI app factory
│   ├── alembic/              # DB migrations
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/client.js     # Axios with JWT interceptors
│   │   ├── components/       # AppLayout (sidebar)
│   │   ├── context/          # AuthContext (global auth state)
│   │   └── pages/            # Login, Register, Dashboard, Query, History
│   ├── Dockerfile
│   └── nginx.conf
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🔑 Environment Variables

| Variable | Default | Description |
|---|---|---|
| `POSTGRES_*` | `raguser/ragpassword/ragdb` | Database credentials |
| `SECRET_KEY` | **change this** | JWT signing secret |
| `LLM_PROVIDER` | `local` | `openai` or `local` |
| `OPENAI_API_KEY` | — | Required if `LLM_PROVIDER=openai` |
| `EMBEDDING_PROVIDER` | `local` | `openai` or `local` |
| `CHUNK_SIZE` | `512` | Characters per chunk |
| `CHUNK_OVERLAP` | `64` | Overlap between chunks |
| `TOP_K` | `5` | Chunks retrieved per query |

---

## 🔐 API Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/auth/register` | Public | Register user |
| POST | `/auth/login` | Public | Login → tokens |
| POST | `/auth/refresh` | Public | Refresh access token |
| GET | `/auth/me` | User | Current user profile |
| POST | `/documents/upload` | User | Upload + process PDF |
| GET | `/documents/` | User | List documents |
| DELETE | `/documents/{id}` | User/Admin | Delete document |
| POST | `/query/` | User | RAG query |
| GET | `/query/history` | User | Query history |
| GET | `/admin/users` | **Admin** | List all users |
| GET | `/admin/usage-stats` | **Admin** | LLM usage analytics |
| GET | `/health` | Public | Health check |

---

## 🧠 Design Decisions (Interview-Ready)

### Why Chunk Size Matters
LLMs have a fixed context window (e.g., 4096 tokens). A 50-page PDF won't fit. Chunking splits documents into retrievable pieces. **Smaller chunks** = higher precision but fragmented context. **Larger chunks** = richer context but noisier retrieval. The sweet spot is **300–512 characters** (~100 tokens).

**Overlap** prevents losing context at chunk boundaries. Without it, a sentence split across two chunks would be missed by both.

### Why Cosine Similarity
Cosine similarity measures the **angle** between two vectors, not their magnitude. This means a long document chunk (higher L2 norm) is not unfairly penalized vs. a short query. Since our embeddings are L2-normalized, cosine similarity equals the dot product — making it both semantically meaningful and computationally cheap.

### FAISS vs pgvector

| | FAISS | pgvector |
|---|---|---|
| Speed | ⚡ Fastest | Good (with HNSW index) |
| Persistence | Manual | PostgreSQL (ACID) |
| SQL joins | ❌ | ✅ Filter by user, doc |
| Ops overhead | Extra service | Part of Postgres |
| Scale limit | ~∞ (in-memory) | ~10M vectors (then use Pinecone) |

**Verdict**: pgvector wins for production multi-tenant apps. FAISS for pure ML research pipelines.

### Reducing Hallucinations
1. **System prompt grounding**: "Answer ONLY from the provided context."
2. **Temperature = 0**: Deterministic — disables creative drift.
3. **Source citations**: Users can verify every claim.
4. **Relevance thresholds**: Only use chunks above a minimum similarity score.
5. **Fallback message**: If no relevant chunks found, say so explicitly.

### Scaling the System
```
Today (MVP):         FastAPI → pgvector → OpenAI
At 100K users:       + Celery/Redis for async embedding jobs
                     + HNSW index on pgvector (already in migration)
                     + Horizontal FastAPI behind load balancer
At 1M chunks:        Migrate vector DB to Pinecone/Qdrant
                     Store PDFs in S3 (not local volume)
At 10M users:        Separate embedding inference service
                     Read replica for analytics queries
                     Multi-region deployment
```

---

## 🔧 Development (Without Docker)

```bash
# Backend
cd backend
python -m venv venv && source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
# Set DATABASE_URL in .env pointing to local Postgres
alembic upgrade head
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

---

## 🧪 Testing Workflow

```bash
# 1. Register
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@rag.com","password":"Test1234!","role":"user"}'

# 2. Login
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@rag.com","password":"Test1234!"}' | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 3. Upload PDF
curl -X POST http://localhost:8000/documents/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@sample.pdf"

# 4. Query
curl -X POST http://localhost:8000/query/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question":"What is this document about?","top_k":5}'
```

---

## 📈 Future Enhancements
- [ ] Async PDF processing with Celery + Redis
- [ ] Streaming LLM responses (Server-Sent Events)
- [ ] S3 file storage
- [ ] Role-based document access control
- [ ] Similarity score threshold filtering
- [ ] Multi-document query with cross-reference
- [ ] Re-ranking with a cross-encoder model

---

*Built for 12+ LPA product engineering roles. All design decisions are industry-grade and interview-ready.*
