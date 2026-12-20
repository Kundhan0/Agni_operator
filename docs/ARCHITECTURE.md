# AGNI-OPERATOR Architecture

## Overview
AGNI-OPERATOR is an independent, advisory industrial safety intelligence service for the AGNI platform. It combines:
1. **RAG Knowledge Base (Qdrant + Configurable Embedder):** 1,923 verified chunks from Indian industrial safety regulations (DGFASLI Model Factories Rules 2020, OSHWC Code 2020), NDMA Chemical Disasters Guidelines, OSHA standards, manufacturer sensor datasheets, and U.S. CSB incident reports.
2. **Structured Operational Database (SQLAlchemy / PostgreSQL / SQLite):** 18 relational tables storing facility zones, occupancy, camera coverage confidence, sensor telemetry, machinery status, fire predictions vs. confirmed detections, incidents, emergency procedures, and conversation history.
3. **Configurable External LLM Layer:** OpenAI-compatible provider abstraction (`app/llm/`) with timeouts, retries, HTTP 429 handling, and deterministic grounded fallback.
4. **Safety Controller Boundary:** Read-only advisory tools (`app/tools/operator_tools.py`) and explicit blocking of physical hardware actuation (`app/security/safety_guard.py`).

## Request Flow
`Frontend (React/Vite)` → `FastAPI (/api/v1/operator/*)` → `Security Guard (Rate Limit, Auth, Physical-Control Gate)` → `AgniOperatorAgent` → `Tools (DB Services + Qdrant RAG)` → `ResponseGenerationService (External LLM or Deterministic Fallback)` → `Persisted Conversation + Citations`.
