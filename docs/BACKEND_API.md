# AGNI-OPERATOR API Reference

Base URL: `http://localhost:8010/api/v1/operator`

## Authentication & Rate Limiting
- When `AUTH_ENABLED=true`, include `Authorization: Bearer <API_AUTH_TOKEN>`.
- Sliding-window rate limiting is enforced per client IP (`RATE_LIMIT_REQUESTS` per `RATE_LIMIT_WINDOW_SECONDS`).

## Endpoints

### 1. `GET /health`
Returns backend health, database seed status, Qdrant index count (`1923` chunks), configured LLM provider metadata (never exposing `LLM_API_KEY`), and advisory-only safety policy flag.

### 2. `POST /chat`
Stateful operator conversation endpoint with persisted history, tool calls, and RAG citations.
- **Request:**
  ```json
  {
    "message": "What should I do if the temperature of Furnace Room 02 increases abnormally?",
    "conversation_id": null,
    "operator_id": "operator-console",
    "category_filter": null
  }
  ```
- **Response:** `conversation_id`, `answer`, `citations[]`, `tool_calls[]`, `source_types[]`, `fallback_used`, `safety_notice`.

### 3. `POST /query`
Stateless single-turn operator query endpoint.
- **Request:** `{"query": "Is there any dangerous situation in the factory?", "category_filter": null}`

### 4. `GET /knowledge/search`
Semantic vector + lexical reranked search across Qdrant.
- **Query Params:** `q` (required), `category` (optional), `verification_status` (optional), `top_k` (1..20, default 6).

### 5. `GET /knowledge/catalogue`
Returns the verified Phase 1 source catalogue (`metadata/source_catalogue.csv`) and validation summary.

### 6. `GET /factory/summary`
Returns synthetic plant profile, risk overview, zone occupancy & confidence scores, machinery statuses, fire predictions vs confirmed detections, vision AI events, and latest blueprint reference.

### 7. `GET /sensors/summary`
Returns sensor inventory, latest readings, anomaly counts, and verified manufacturer datasheet references (`sensor_knowledge.json`). Optional `?zone=` filter.

### 8. `GET /incidents`
Returns synthetic operational incident records (`?severity=`, `?status=`, `?limit=`) alongside verified historical U.S. CSB investigation summaries.

### 9. `GET /conversations` & `GET /conversations/{conversation_id}`
Lists persisted operator chat sessions and retrieves full message history with citations.
