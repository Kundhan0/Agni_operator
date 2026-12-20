# AGNI Central Platform Integration Guide

## Overview
AGNI-OPERATOR is designed as an independent microservice that will connect to the future **AGNI Central Backend / API Gateway** and **AGNI-HAZEMAP** frontend.

## Service Contract
- **Base Prefix:** `/api/v1/operator`
- **Health Check:** `GET /api/v1/operator/health` (returns `status`, `qdrant.points_indexed`, `llm.configured`, `safety_policy.physical_control_enabled: false`).
- **Primary Query Endpoints:** `POST /api/v1/operator/chat` and `POST /api/v1/operator/query`.
- **Operational Read Endpoints:** `GET /factory/summary`, `GET /sensors/summary`, `GET /incidents`, `GET /knowledge/search`.
- **Authentication:** Enable `AUTH_ENABLED=true` and `API_AUTH_TOKEN` in `.env` so the Central Gateway authenticates via `Authorization: Bearer <token>`.
- **CORS:** Configure `CORS_ORIGINS` in `.env` to include the deployed `AGNI-HAZEMAP` origin.
- **Safety Boundary:** AGNI-OPERATOR never executes physical actuations; any hardware control must be routed by the Central Gateway to a separate authorized safety controller.
