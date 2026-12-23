"""FastAPI v1 routes for AGNI-OPERATOR."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.container import ServiceContainer, get_container
from app.database.session import get_db
from app.schemas.operator import OperatorChatRequest, OperatorChatResponse, OperatorQueryRequest
from app.security.safety_guard import enforce_security

router = APIRouter(prefix="/api/v1/operator", tags=["AGNI-OPERATOR"])


@router.get("/health")
async def get_health(
    container: ServiceContainer = Depends(get_container),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    from app.models.entities import Factory

    factory_count = db.query(Factory).count()
    llm_status = await container.llm_service.status()
    qdrant_status = container.qdrant_store.health()
    return {
        "status": "healthy",
        "service": container.settings.app_name,
        "version": container.settings.app_version,
        "environment": container.settings.app_env,
        "auth_enabled": container.settings.auth_enabled,
        "database_seeded": factory_count > 0,
        "llm": llm_status,
        "qdrant": qdrant_status,
        "gateway": container.gateway_client.status(),
        "safety_policy": {
            "physical_control_enabled": False,
            "mode": "advisory_only",
        },
    }


@router.post("/chat", response_model=OperatorChatResponse)
async def operator_chat(
    payload: OperatorChatRequest,
    _client: str = Depends(enforce_security),
    container: ServiceContainer = Depends(get_container),
    db: Session = Depends(get_db),
) -> OperatorChatResponse:
    result = await container.agent.handle_query(
        db=db,
        query=payload.message,
        conversation_id=payload.conversation_id,
        operator_id=payload.operator_id,
        category_filter=payload.category_filter,
    )
    return OperatorChatResponse(**result)


@router.post("/query", response_model=OperatorChatResponse)
async def operator_query(
    payload: OperatorQueryRequest,
    _client: str = Depends(enforce_security),
    container: ServiceContainer = Depends(get_container),
    db: Session = Depends(get_db),
) -> OperatorChatResponse:
    result = await container.agent.handle_query(
        db=db,
        query=payload.query,
        conversation_id=None,
        operator_id="stateless-query",
        category_filter=payload.category_filter,
    )
    return OperatorChatResponse(**result)


@router.get("/knowledge/search")
def knowledge_search(
    q: str = Query(..., min_length=1, max_length=500, description="Search query"),
    category: Optional[str] = Query(default=None),
    verification_status: Optional[str] = Query(default=None),
    top_k: int = Query(default=6, ge=1, le=20),
    _client: str = Depends(enforce_security),
    container: ServiceContainer = Depends(get_container),
) -> Dict[str, Any]:
    hits = container.knowledge_service.search_knowledge(
        query=q,
        top_k=top_k,
        category=category,
        verification_status=verification_status,
    )
    return {
        "query": q,
        "count": len(hits),
        "results": hits,
    }


@router.get("/knowledge/catalogue")
def knowledge_catalogue(
    _client: str = Depends(enforce_security),
    container: ServiceContainer = Depends(get_container),
) -> Dict[str, Any]:
    sources = container.knowledge_service.get_source_catalogue()
    return {
        "total_sources": len(sources),
        "validation_summary": container.knowledge_service.get_validation_summary(),
        "sources": sources,
    }


@router.get("/incidents")
def get_incidents(
    severity: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    _client: str = Depends(enforce_security),
    container: ServiceContainer = Depends(get_container),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    return container.incident_service.get_incidents(db=db, severity=severity, status=status, limit=limit)


@router.get("/factory/summary")
def get_factory_summary(
    _client: str = Depends(enforce_security),
    container: ServiceContainer = Depends(get_container),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    return container.factory_service.get_factory_summary(db=db)


@router.get("/sensors/summary")
def get_sensors_summary(
    zone: Optional[str] = Query(default=None),
    _client: str = Depends(enforce_security),
    container: ServiceContainer = Depends(get_container),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    return container.sensor_service.get_sensors_summary(db=db, zone_filter=zone)


@router.get("/conversations")
def list_conversations(
    limit: int = Query(default=25, ge=1, le=100),
    _client: str = Depends(enforce_security),
    container: ServiceContainer = Depends(get_container),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    items = container.conversation_manager.list_conversations(db=db, limit=limit)
    return {"count": len(items), "conversations": items}


@router.get("/conversations/{conversation_id}")
def get_conversation(
    conversation_id: str,
    _client: str = Depends(enforce_security),
    container: ServiceContainer = Depends(get_container),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    msgs = container.conversation_manager.get_recent_messages(db=db, conversation_id=conversation_id, limit=100)
    if not msgs:
        raise HTTPException(status_code=404, detail=f"Conversation '{conversation_id}' not found or empty.")
    return {"conversation_id": conversation_id, "messages": msgs}


@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    operator_id: str = Query(..., min_length=1, max_length=128),
    _client: str = Depends(enforce_security),
    container: ServiceContainer = Depends(get_container),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    outcome = container.conversation_manager.delete_conversation(
        db=db, conversation_id=conversation_id, operator_id=operator_id
    )
    if outcome == "not_found":
        raise HTTPException(status_code=404, detail=f"Conversation '{conversation_id}' not found.")
    if outcome == "forbidden":
        raise HTTPException(status_code=403, detail="Not authorized to delete this conversation.")
    return {"deleted": True, "conversation_id": conversation_id}
