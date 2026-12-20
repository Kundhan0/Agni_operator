"""Qdrant vector store manager for the AGNI-OPERATOR RAG knowledge base."""

from __future__ import annotations

import json
import logging
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from app.core.config import Settings
from app.rag.embeddings import BaseEmbedder, get_embedder

logger = logging.getLogger("agni_operator.rag.qdrant")


class QdrantKnowledgeStore:
    """Manages Qdrant collection creation, chunk ingestion, and semantic vector search."""

    def __init__(self, settings: Settings, embedder: Optional[BaseEmbedder] = None) -> None:
        self.settings = settings
        self.collection_name = settings.qdrant_collection
        self.embedder = embedder or get_embedder(settings)

        if settings.qdrant_url.strip():
            self.client = QdrantClient(
                url=settings.qdrant_url.strip(),
                api_key=settings.qdrant_api_key.strip() or None,
                timeout=20.0,
            )
            self.mode = "remote_server"
        else:
            local_path = Path(settings.qdrant_local_path)
            if not local_path.is_absolute():
                local_path = settings.storage_dir.parent / local_path
            local_path.mkdir(parents=True, exist_ok=True)
            self.client = QdrantClient(path=str(local_path))
            self.mode = "embedded_local"

    def collection_exists(self) -> bool:
        collections = self.client.get_collections().collections
        return any(c.name == self.collection_name for c in collections)

    def count_points(self) -> int:
        if not self.collection_exists():
            return 0
        return int(self.client.count(collection_name=self.collection_name, exact=True).count)

    def ingest_from_jsonl(self, jsonl_path: Optional[Path] = None, force_recreate: bool = False) -> int:
        path = jsonl_path or (
            self.settings.resolved_data_root
            / "datasets"
            / "processed"
            / "jsonl"
            / "agni_operator_rag_chunks.jsonl"
        )
        if not path.exists():
            raise FileNotFoundError(f"RAG JSONL dataset not found at {path}")

        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if not records:
            return 0

        existing_count = self.count_points()
        if existing_count == len(records) and not force_recreate:
            # Ensure local embedder is ready if model file exists
            logger.info("Qdrant collection '%s' already has %d points.", self.collection_name, existing_count)
            return existing_count

        texts = [f"{r.get('topic', '')}\n{r.get('content', '')}" for r in records]
        self.embedder.fit(texts)
        vectors = self.embedder.embed_documents(texts)
        vector_dim = len(vectors[0])

        if self.collection_exists():
            self.client.delete_collection(collection_name=self.collection_name)

        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(size=vector_dim, distance=Distance.COSINE),
        )

        batch_size = 200
        for start in range(0, len(records), batch_size):
            batch_records = records[start : start + batch_size]
            batch_vectors = vectors[start : start + batch_size]
            points = []
            for rec, vec in zip(batch_records, batch_vectors):
                point_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, rec["chunk_id"]))
                payload = {
                    "chunk_id": rec["chunk_id"],
                    "source_id": rec.get("source_id", ""),
                    "category": rec["category"],
                    "topic": rec["topic"],
                    "content": rec["content"],
                    "source": rec["source"],
                    "source_url": rec["source_url"],
                    "publication_date": rec["publication_date"],
                    "industry": rec["industry"],
                    "verification_status": rec["verification_status"],
                    "data_origin": rec.get("data_origin", "primary_document"),
                    "word_count": rec.get("word_count", 0),
                }
                points.append(PointStruct(id=point_id, vector=vec, payload=payload))
            self.client.upsert(collection_name=self.collection_name, points=points)

        total = self.count_points()
        logger.info("Indexed %d chunks into Qdrant collection '%s' (%s).", total, self.collection_name, self.mode)
        return total

    def search(
        self,
        query: str,
        limit: int = 12,
        category: Optional[str] = None,
        verification_status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        if self.count_points() == 0:
            self.ingest_from_jsonl()

        query_vec = self.embedder.embed_query(query)
        must_conditions = []
        if category:
            must_conditions.append(FieldCondition(key="category", match=MatchValue(value=category)))
        if verification_status:
            must_conditions.append(
                FieldCondition(key="verification_status", match=MatchValue(value=verification_status))
            )

        q_filter = Filter(must=must_conditions) if must_conditions else None
        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vec,
            query_filter=q_filter,
            limit=limit,
            with_payload=True,
        )

        hits: List[Dict[str, Any]] = []
        for pt in response.points:
            payload = dict(pt.payload or {})
            payload["vector_score"] = round(float(pt.score), 4)
            hits.append(payload)
        return hits

    def close(self) -> None:
        if hasattr(self.client, "close"):
            self.client.close()

    def health(self) -> Dict[str, Any]:
        return {
            "mode": self.mode,
            "collection": self.collection_name,
            "points_indexed": self.count_points(),
            "embedding_model": self.embedder.model_name,
            "embedding_dim": self.embedder.dim,
        }
