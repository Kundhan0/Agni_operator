"""Conversation history manager persisting operator chats and citations in PostgreSQL/SQLite."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models.entities import OperatorConversation, OperatorMessage


class ConversationManager:
    """Manages operator chat sessions, messages, citations, and tool execution traces."""

    def get_or_create_conversation(
        self,
        db: Session,
        conversation_id: Optional[str] = None,
        operator_id: str = "operator-console",
        title: str = "Operator Safety Session",
    ) -> OperatorConversation:
        if conversation_id:
            conv = db.query(OperatorConversation).filter(OperatorConversation.id == conversation_id).first()
            if conv:
                return conv
        new_id = conversation_id or f"CONV-{uuid.uuid4().hex[:10].upper()}"
        conv = OperatorConversation(id=new_id, operator_id=operator_id, title=title[:180])
        db.add(conv)
        db.commit()
        db.refresh(conv)
        return conv

    def append_message(
        self,
        db: Session,
        conversation_id: str,
        role: str,
        content: str,
        citations: Optional[List[Dict[str, Any]]] = None,
        tool_calls: Optional[List[Dict[str, Any]]] = None,
        source_types: Optional[List[str]] = None,
    ) -> OperatorMessage:
        msg = OperatorMessage(
            conversation_id=conversation_id,
            role=role,
            content=content,
            citations_json=citations or [],
            tool_calls_json=tool_calls or [],
            source_types_json=source_types or [],
        )
        db.add(msg)
        conv = db.query(OperatorConversation).filter(OperatorConversation.id == conversation_id).first()
        if conv:
            conv.updated_at = datetime.now(timezone.utc)
            if role == "user" and conv.title == "Operator Safety Session":
                conv.title = content[:80]
        db.commit()
        db.refresh(msg)
        return msg

    def get_recent_messages(self, db: Session, conversation_id: str, limit: int = 8) -> List[Dict[str, Any]]:
        rows = (
            db.query(OperatorMessage)
            .filter(OperatorMessage.conversation_id == conversation_id)
            .order_by(desc(OperatorMessage.id))
            .limit(limit)
            .all()
        )
        rows.reverse()
        return [
            {
                "id": r.id,
                "role": r.role,
                "content": r.content,
                "citations": r.citations_json or [],
                "tool_calls": r.tool_calls_json or [],
                "source_types": r.source_types_json or [],
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]

    def list_conversations(self, db: Session, limit: int = 25) -> List[Dict[str, Any]]:
        convs = (
            db.query(OperatorConversation)
            .order_by(desc(OperatorConversation.updated_at))
            .limit(limit)
            .all()
        )
        result = []
        for c in convs:
            msgs = self.get_recent_messages(db, c.id, limit=50)
            result.append({
                "conversation_id": c.id,
                "operator_id": c.operator_id,
                "title": c.title,
                "message_count": len(msgs),
                "created_at": c.created_at.isoformat(),
                "updated_at": c.updated_at.isoformat(),
                "messages": msgs,
            })
        return result

    def delete_conversation(self, db: Session, conversation_id: str, operator_id: str) -> str:
        """Delete a conversation only if owned by operator_id. Returns 'deleted' | 'forbidden' | 'not_found'."""
        conv = db.query(OperatorConversation).filter(OperatorConversation.id == conversation_id).first()
        if not conv:
            return "not_found"
        if conv.operator_id != operator_id:
            return "forbidden"
        db.query(OperatorMessage).filter(OperatorMessage.conversation_id == conversation_id).delete()
        db.delete(conv)
        db.commit()
        return "deleted"
