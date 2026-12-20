# VALIDATION_REPORT.md — AGNI-OPERATOR

**Validation Date:** 2026-12-20  
**Stage:** Stage 4 — Post-Reorganization Validation

## 1. Live Backend & Database Validation
- **Live Server (`http://127.0.0.1:8010/api/v1/operator/health`):** `200 OK`
  - `status`: `healthy`
  - `database_seeded`: `true`
  - `llm`: `nvidia-nim` (`nvidia/nemotron-3.5-lightning-30b-a3b`, `configured: true`, `mode: external_api`)
  - `qdrant`: `embedded_local`, collection `agni_operator_knowledge`, `points_indexed: 1923`, `embedding_model: local-lsa-384` (`384` dims)
  - `safety_policy`: `physical_control_enabled: false`, `mode: advisory_only`

## 2. Frontend Build Validation
- **Command:** `cd frontend && npm run build`
- **Result:** **PASSED** in `688ms` (1,585 modules transformed; `dist/assets/index-CdCRY0xr.css` 26.17 kB, `dist/assets/index-D5eiLqvJ.js` 184.78 kB).

## 3. Pytest Suite
- **Unit Tests (`test_llm_provider.py`, `test_prompt_injection_sanitization`, `test_physical_control_boundary`):** **6 PASSED, 0 FAILED**.
- **Embedded Qdrant Lock Note:** While the live `uvicorn` server (PID `67333`) is running against `storage/qdrant_db`, embedded local Qdrant holds an exclusive file lock (`.lock`), causing concurrent `pytest` Qdrant-opening tests (`1` failed, `10` setup errors) to report `Storage folder ... is already accessed by another instance of Qdrant client`. Stop `uvicorn` before running the full 17-test `pytest` suite in embedded mode, or use Qdrant Server (`QDRANT_URL=http://localhost:6333`).
