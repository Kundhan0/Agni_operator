#!/usr/bin/env python3
"""Ingest Phase 1 RAG JSONL knowledge base into Qdrant vector store."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import configure_logging, get_settings
from app.rag.qdrant_store import QdrantKnowledgeStore


def main() -> None:
    settings = get_settings()
    configure_logging(settings)
    store = QdrantKnowledgeStore(settings)
    count = store.ingest_from_jsonl(force_recreate="--force" in sys.argv)
    print(f"Qdrant ingestion complete: {count} chunks indexed in '{store.collection_name}' ({store.mode}).")


if __name__ == "__main__":
    main()
