# PROJECT_AUDIT.md — AGNI-OPERATOR

**Audit Date:** 2026-12-20  
**Project Root:** `/home/kundhan/Documents/Data_OperatorAi/agni-operator`  
**Companion Data Repository:** `/home/kundhan/Documents/Data_OperatorAi/agni-operator-data`  
**Audit Stage:** Stage 1 — Initial Inspection (Read-Only)

---

## 1. Project Identity & Classification

- **Project Name:** `AGNI-OPERATOR`
- **Primary Classification:** Complete AI Agent / LLM + RAG Application (FastAPI Backend + React/Vite Testing Frontend), paired with an independent Phase 1 dataset collection & RAG preparation pipeline (`agni-operator-data`).
- **Purpose:** Industrial safety intelligence assistant for the AGNI platform. Answers operator queries using:
  1. Verified regulatory, fire/emergency, machinery/LOTO, sensor datasheet, and CSB incident knowledge (`1,923` chunks indexed in Qdrant).
  2. Structured operational fixtures (SQLAlchemy ORM with PostgreSQL support and SQLite local fallback) clearly labeled as synthetic (`is_synthetic=true`).
  3. A single configurable OpenAI-compatible external LLM API (currently configured for NVIDIA NIM `nvidia/nemotron-3.5-lightning-30b-a3b` in `.env`), with deterministic grounded fallback.
- **Safety Boundary:** Strictly advisory. Physical actuation requests (fire suppression, breakers, machinery, security doors, ESD) are blocked at the security layer (`app/security/safety_guard.py`).

---

## 2. Current Architecture & Inventory

### A. Backend (`backend/`)
- **Entrypoint:** `backend/app/main.py` (FastAPI with lifespan DB init/seed + Qdrant check + CORS).
- **API Routes:** `backend/app/api/routes.py` (`/api/v1/operator/*`):
  - `GET /health`
  - `POST /chat`, `POST /query`
  - `GET /knowledge/search`, `GET /knowledge/catalogue`
  - `GET /factory/summary`, `GET /sensors/summary`, `GET /incidents`
  - `GET /conversations`, `GET /conversations/{conversation_id}`
- **Core & Container:** `backend/app/core/config.py` (Pydantic `BaseSettings` + `SecretRedactingFilter`), `backend/app/core/container.py` (`ServiceContainer`).
- **LLM Abstraction:** `backend/app/llm/base.py`, `openai_compatible.py`, `factory.py`.
- **RAG & Embeddings:** `backend/app/rag/embeddings.py` (`LocalTfidfSvdEmbedder` 384-dim LSA + `OpenAICompatibleEmbedder`), `backend/app/rag/qdrant_store.py`, `backend/app/rag/retriever.py` (hybrid vector + lexical reranker).
- **Database & Models:** `backend/app/database/session.py`, `seed.py`, `backend/app/models/entities.py` (18 ORM tables).
- **Domain Services & Agent:** `app/services/*` (7 services) + `app/agents/operator_agent.py` + `app/tools/operator_tools.py`.
- **Security:** `app/security/safety_guard.py` (prompt-injection sanitization, physical-control blocking, sliding-window rate limiter, optional Bearer auth).
- **Tests:** `backend/tests/` (`test_api_integration.py`, `test_llm_provider.py`, `test_security_and_rag.py` — 17 tests).
- **Dependencies:** `backend/requirements.txt` + `backend/.venv/` (local virtualenv).

### B. Frontend (`frontend/`)
- **Stack:** React 18 + Vite 6 + Tailwind CSS v4 (`@tailwindcss/vite`) + `lucide-react`.
- **Structure:** `frontend/src/pages/App.jsx`, `components/` (`ChatInterface.jsx`, `CitationsPanel.jsx`, `DataOriginBadge.jsx`, `FactorySummaryPanel.jsx`, `SensorsPanel.jsx`, `IncidentsPanel.jsx`), `hooks/useOperatorDashboard.js`, `services/api.js`, `styles/index.css`.
- **API Configuration:** Uses `import.meta.env.VITE_API_BASE_URL || "/api/v1/operator"` with Vite dev proxy in `vite.config.js`.

### C. Data, Storage & Runtime Assets
- **Phase 1 Data (`../agni-operator-data/`, 38 MB):** Untouched external data collection project containing 23 raw PDFs, processed `.txt`/`.md`/`.json`/`.csv`, `agni_operator_rag_chunks.jsonl` (1,923 chunks), metadata, and collection scripts.
- **Runtime Storage (`storage/`):** Embedded Qdrant DB (`storage/qdrant_db/`), LSA embedder pickle (`storage/embedder_lsa.pkl`), and SQLite DB (`storage/agni_operator.db`).
- **Logs (`logs/`):** `logs/agni_operator.log`.

### D. Configuration, Deployment & Documentation
- **Configs:** `.env` (contains live NVIDIA NIM key — excluded by `.gitignore`), `.env.example`, `configs/safety_policy.json`.
- **Deployment:** `docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile`, `scripts/run_backend.sh`, `scripts/run_frontend.sh`, `scripts/ingest_qdrant.py`.
- **Documentation:** `README.md`, `documentation/API_REFERENCE.md`.

### E. Git & GitHub Status
- Neither `agni-operator` nor `agni-operator-data` is initialized as a Git repository yet.

---

## 3. Audit Findings & Gaps to Address in Stage 3

1. **Hardcoded Local Absolute Paths:**
   - `backend/app/core/config.py` defaults `data_root` to `/home/kundhan/Documents/Data_OperatorAi/agni-operator-data`. Should default to `PROJECT_ROOT.parent / "agni-operator-data"` (portable relative path) overridable via `DATA_ROOT`.
   - `docker-compose.yml` mounts `/home/kundhan/Documents/Data_OperatorAi/agni-operator-data:/data/agni-operator-data:ro`. Should use `${DATA_ROOT:-../agni-operator-data}:/data/agni-operator-data:ro`.
   - `.env.example` lists `DATA_ROOT=/home/kundhan/Documents/Data_OperatorAi/agni-operator-data`. Should use `DATA_ROOT=../agni-operator-data`.
2. **Documentation Structure:**
   - Currently uses `documentation/API_REFERENCE.md`. Needs standardized `docs/` directory with `ARCHITECTURE.md`, `BACKEND_API.md`, `FRONTEND.md`, `MODEL_INFORMATION.md`, `DEPLOYMENT.md`, `INTEGRATION_GUIDE.md`, and `VALIDATION_REPORT.md`.
3. **Frontend `.env.example`:**
   - Add `frontend/.env.example` documenting `VITE_API_BASE_URL` for standalone production/staging builds.
4. **GitHub Readiness:**
   - Total `agni-operator` size is 613 MB due to `backend/.venv/`, `frontend/node_modules/`, and `storage/`. All three are already in `.gitignore` and must remain excluded from Git.
