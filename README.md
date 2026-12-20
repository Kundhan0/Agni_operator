# AGNI-OPERATOR — Industrial Safety Intelligence Assistant (Phase 2)

Independent RAG + operational intelligence backend and control-room testing frontend for **AGNI MAP**.

## Key Architecture Principles

- **Untouched Phase 1 Knowledge Base:** Reads directly from `/home/kundhan/Documents/Data_OperatorAi/agni-operator-data` without modifying or duplicating raw files.
- **Single Configurable External LLM:** Supports any OpenAI-compatible endpoint (`OpenAI`, `OpenRouter`, `Groq`, `Together`, `DeepSeek`, `Ollama`, `vLLM`) via `.env` with timeout, retry, rate-limit handling, and credential redaction in logs. Falls back cleanly to deterministic grounded synthesis if no external API key is configured.
- **Vector RAG + Structured DB:** Qdrant vector store (`1,923` indexed chunks) with hybrid lexical reranking + SQLAlchemy ORM (PostgreSQL-ready via `DATABASE_URL` with local SQLite fallback).
- **Strict Safety Controller Boundary:** Advisory only. Physical control requests (fire suppression, breakers, machinery, security doors, ESD) are blocked at the security layer.
- **Source Provenance Distinction:** Explicitly separates `[Verified Source Information]`, `[Synthetic Test Fixtures]`, `[Historical Information]`, and `[Missing / Unavailable Information]`.

## Quick Start (Local Standalone)

### 1. Configure Environment & Single LLM API Key

Edit `/home/kundhan/Documents/Data_OperatorAi/agni-operator/.env`:

```env
LLM_PROVIDER_NAME=openai-compatible
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL_NAME=gpt-4o-mini
LLM_API_KEY=your_api_key_here
```

*(If `LLM_API_KEY` is left empty, AGNI-OPERATOR runs in deterministic grounded fallback mode using Qdrant RAG and database tools.)*

### 2. Run Backend (Port `8010`)

```bash
cd /home/kundhan/Documents/Data_OperatorAi/agni-operator
./scripts/run_backend.sh
```

### 3. Run Frontend (Port `5173`)

```bash
cd /home/kundhan/Documents/Data_OperatorAi/agni-operator
./scripts/run_frontend.sh
```

Open `http://localhost:5173`.

### 4. Run Automated Tests

```bash
cd /home/kundhan/Documents/Data_OperatorAi/agni-operator/backend
PYTHONPATH=. .venv/bin/pytest -v
```

### 5. Docker Compose (PostgreSQL + Qdrant Server)

```bash
cd /home/kundhan/Documents/Data_OperatorAi/agni-operator
docker compose up --build
```

## Documentation
- [Architecture](docs/ARCHITECTURE.md)
- [Backend API Reference](docs/BACKEND_API.md)
- [Testing Frontend](docs/FRONTEND.md)
- [Model & Embedding Information](docs/MODEL_INFORMATION.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [AGNI Central Integration Guide](docs/INTEGRATION_GUIDE.md)
- [Validation Report](docs/VALIDATION_REPORT.md)
