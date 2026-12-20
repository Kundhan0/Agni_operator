"""Pydantic request and response schemas for AGNI-OPERATOR API."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class OperatorChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000, description="Operator natural-language query")
    conversation_id: Optional[str] = Field(default=None, max_length=64)
    operator_id: str = Field(default="operator-console", max_length=80)
    category_filter: Optional[str] = Field(default=None, max_length=64)


class OperatorQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    category_filter: Optional[str] = Field(default=None, max_length=64)


class CitationItem(BaseModel):
    chunk_id: str
    category: str
    topic: str
    source: str
    source_url: str
    publication_date: str
    verification_status: str
    source_classification: str
    relevance_score: float
    excerpt: str


class OperatorChatResponse(BaseModel):
    conversation_id: str
    answer: str
    citations: List[CitationItem] = []
    tool_calls: List[Dict[str, Any]] = []
    source_types: List[str] = []
    fallback_used: bool = False
    safety_notice: str
