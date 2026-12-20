"""Knowledge base service reading Phase 1 metadata and wrapping RAG retrieval."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import Settings
from app.rag.retriever import RAGRetrieverService


class KnowledgeBaseService:
    """Provides verified document catalogue, sensor specs, and semantic search."""

    def __init__(self, settings: Settings, retriever: RAGRetrieverService) -> None:
        self.settings = settings
        self.retriever = retriever
        self.data_root: Path = settings.resolved_data_root

    def search_knowledge(
        self,
        query: str,
        top_k: int = 6,
        category: Optional[str] = None,
        verification_status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        return self.retriever.retrieve(
            query=query,
            top_k=top_k,
            category=category,
            verification_status=verification_status,
        )

    def get_source_catalogue(self) -> List[Dict[str, str]]:
        path = self.data_root / "metadata" / "source_catalogue.csv"
        if not path.exists():
            return []
        with path.open("r", encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    def get_sensor_reference_specs(self) -> Dict[str, Any]:
        path = self.data_root / "datasets" / "processed" / "json" / "sensor_knowledge.json"
        if not path.exists():
            return {"sensors": []}
        return json.loads(path.read_text(encoding="utf-8"))

    def get_historical_incident_knowledge(self) -> Dict[str, Any]:
        path = self.data_root / "datasets" / "processed" / "json" / "incident_reports.json"
        if not path.exists():
            return {"incidents": []}
        return json.loads(path.read_text(encoding="utf-8"))

    def get_validation_summary(self) -> Dict[str, Any]:
        path = self.data_root / "metadata" / "validation_report.json"
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))
