# Deployment Guide

## Option 1: Local Standalone (SQLite + Embedded Qdrant)
1. Configure `.env` from `.env.example` (set `LLM_API_KEY` if using an external LLM).
2. Ensure `../agni-operator-data` is present (or set `DATA_ROOT`).
3. Start backend (`http://0.0.0.0:8010`):
   ```bash
   ./scripts/run_backend.sh
   ```
4. Start frontend (`http://localhost:5173`):
   ```bash
   ./scripts/run_frontend.sh
   ```

## Option 2: Docker Compose (PostgreSQL 16 + Qdrant Server)
```bash
cp .env.example .env
# Edit .env with your LLM_API_KEY
docker compose up --build
```
- Backend: `http://localhost:8010`
- Frontend: `http://localhost:5173`
- Qdrant: `http://localhost:6333`
- PostgreSQL: `localhost:5432`
