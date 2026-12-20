"""RAG retrieval service with Qdrant semantic search, lexical reranking, and sanitization."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from app.core.config import Settings
from app.rag.qdrant_store import QdrantKnowledgeStore
from app.security.safety_guard import sanitize_retrieved_text


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]{2,}", text.lower()))


class RAGRetrieverService:
    """Retrieves, validates, sanitizes, and reranks chunks from Qdrant."""

    def __init__(self, settings: Settings, store: Optional[QdrantKnowledgeStore] = None) -> None:
        self.settings = settings
        self.store = store or QdrantKnowledgeStore(settings)

    def retrieve(
        self,
        query: str,
        top_k: int = 6,
        category: Optional[str] = None,
        verification_status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        candidate_k = max(top_k * 3, 18)
        raw_hits = self.store.search(
            query=query,
            limit=candidate_k,
            category=category,
            verification_status=verification_status,
        )

        q_tokens = _tokenize(query)
        reranked: List[Dict[str, Any]] = []

        for hit in raw_hits:
            # Validate required attribution fields
            if not hit.get("chunk_id") or not hit.get("content") or not hit.get("source"):
                continue

            doc_text = f"{hit.get('topic', '')} {hit.get('content', '')}"
            d_tokens = _tokenize(doc_text)
            overlap = len(q_tokens & d_tokens) / max(1, len(q_tokens))

            vec_score = float(hit.get("vector_score", 0.0))
            # Boost verified primary regulatory/technical/CSB sources slightly over synthetic examples
            ver_boost = 0.06 if hit.get("verification_status") == "verified_source" else 0.0
            combined_score = round((0.65 * vec_score) + (0.35 * overlap) + ver_boost, 4)

            source_type = (
                "synthetic_example"
                if hit.get("verification_status") == "synthetic_example" or hit.get("data_origin") == "synthetic"
                else "historical_info"
                if hit.get("category") == "incident_reports"
                else "verified_source"
            )

            reranked.append({
                "chunk_id": hit["chunk_id"],
                "source_id": hit.get("source_id", ""),
                "category": hit["category"],
                "topic": hit["topic"],
                "content": sanitize_retrieved_text(hit["content"]),
                "source": hit["source"],
                "source_url": hit.get("source_url", ""),
                "publication_date": hit.get("publication_date", ""),
                "industry": hit.get("industry", ""),
                "verification_status": hit["verification_status"],
                "data_origin": hit.get("data_origin", "primary_document"),
                "source_classification": source_type,
                "vector_score": vec_score,
                "lexical_overlap": round(overlap, 4),
                "relevance_score": combined_score,
            })

        reranked.sort(key=lambda x: x["relevance_score"], reverse=True)
        return reranked[:top_k]
