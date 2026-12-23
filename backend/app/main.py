"""FastAPI application entrypoint for AGNI-OPERATOR."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as operator_router
from app.core.config import configure_logging, get_settings
from app.core.container import get_container
from app.database.seed import seed_database
from app.database.session import SessionLocal, init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    logger = configure_logging(settings)
    logger.info("Initializing AGNI-OPERATOR database and Qdrant knowledge store...")
    init_db()
    with SessionLocal() as db:
        seed_database(db)

    container = get_container()
    if container.qdrant_store.count_points() == 0:
        try:
            container.qdrant_store.ingest_from_jsonl()
        except FileNotFoundError as exc:
            logger.warning(
                "Qdrant knowledge corpus not found at DATA_ROOT=%s (%s). "
                "Starting in degraded RAG mode (0 indexed chunks); set DATA_ROOT or run scripts/ingest_qdrant.py.",
                settings.resolved_data_root,
                exc,
            )
    logger.info(
        "AGNI-OPERATOR ready (Qdrant points=%d, LLM configured=%s)",
        container.qdrant_store.count_points(),
        container.llm_service.is_available(),
    )
    yield
    container.qdrant_store.close()
    get_container.cache_clear()
    logger.info("Shutting down AGNI-OPERATOR backend.")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="AGNI-OPERATOR Industrial Safety Intelligence API",
        version=settings.app_version,
        description="Advisory industrial safety RAG + operational intelligence backend for AGNI MAP.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )
    app.include_router(operator_router)
    return app


app = create_app()
