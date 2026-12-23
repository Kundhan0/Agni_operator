"""AGNI-OPERATOR Agent Orchestrator coordinating tools, RAG, LLM, and safety guardrails."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.llm.base import LLMMessage
from app.security.safety_guard import detect_physical_control_request
from app.services.conversation_service import ConversationManager
from app.services.factory_service import FactoryStatusService
from app.services.gateway_client import GatewayStateClient
from app.services.incident_service import IncidentAnalysisService
from app.services.knowledge_service import KnowledgeBaseService
from app.services.llm_service import LLMService
from app.services.response_service import ResponseGenerationService, SYSTEM_PROMPT
from app.services.sensor_service import SensorInformationService
from app.tools.operator_tools import OPENAI_TOOL_SCHEMAS, OperatorToolExecutor


class AgniOperatorAgent:
    """Central intelligence orchestrator with tool-calling and strict safety boundaries."""

    def __init__(
        self,
        llm_service: LLMService,
        knowledge_service: KnowledgeBaseService,
        sensor_service: SensorInformationService,
        incident_service: IncidentAnalysisService,
        factory_service: FactoryStatusService,
        conversation_manager: ConversationManager,
        response_service: ResponseGenerationService,
        gateway_client: Optional[GatewayStateClient] = None,
    ) -> None:
        self.llm_service = llm_service
        self.knowledge_service = knowledge_service
        self.sensor_service = sensor_service
        self.incident_service = incident_service
        self.factory_service = factory_service
        self.conversation_manager = conversation_manager
        self.response_service = response_service
        self.gateway_client = gateway_client
        self.tool_executor = OperatorToolExecutor(
            factory_service=factory_service,
            sensor_service=sensor_service,
            incident_service=incident_service,
            knowledge_service=knowledge_service,
            gateway_client=gateway_client,
        )

    def _plan_tools_for_query(self, query: str) -> List[tuple[str, Dict[str, Any]]]:
        q = query.lower()
        plan: List[tuple[str, Dict[str, Any]]] = []

        if any(k in q for k in ("dangerous", "risk", "condition", "summary", "status", "overview", "blueprint", "restricted", "machinery", "alert")):
            plan.append(("get_factory_safety_summary", {}))

        if any(k in q for k in ("how many", "people", "worker", "occupancy", "server room", "room", "zone")):
            room_match = re.search(r"(server room|furnace room 0?2|machining bay|solvent|switchgear|compressor|zone-[a-z0-9-]+)", q)
            room_q = room_match.group(1) if room_match else "Server Room"
            plan.append(("get_zone_occupancy", {"room_query": room_q}))

        if any(k in q for k in ("incident", "accident", "near miss", "24 hours", "csb", "explosion", "history")):
            plan.append(("get_recent_incidents", {}))

        if any(k in q for k in ("sensor", "temperature", "furnace", "vibration", "pressure", "humidity", "smoke", "flame", "gas", "pt100", "reading")):
            zone_filter = "ZONE-F02" if "furnace" in q else ("ZONE-A2" if "compressor" in q else None)
            plan.append(("get_sensor_telemetry_and_specs", {"zone_filter": zone_filter}))

        if any(k in q for k in ("what should i do", "procedure", "emergency", "evacuat", "fire", "abnormal", "escalat", "loto", "lockout")):
            topic = "furnace" if "furnace" in q or "temperature" in q else ("fire" if "fire" in q else None)
            plan.append(("get_emergency_procedures", {"topic_query": topic}))

        # Always ground with semantic RAG search
        rag_cat = None
        if "sensor" in q or "pt100" in q or "mq-2" in q or "vibration" in q:
            rag_cat = "sensors"
        elif "incident" in q or "csb" in q:
            rag_cat = "incident_reports"
        elif "lockout" in q or "loto" in q or "guarding" in q or "electrical" in q:
            rag_cat = "machinery"
        plan.append(("search_safety_knowledge_base", {"query": query, "category": rag_cat, "top_k": 5}))

        if not any(t[0] != "search_safety_knowledge_base" for t in plan) and any(
            k in q for k in ("factory", "plant", "safety")
        ):
            plan.insert(0, ("get_factory_safety_summary", {}))

        return plan

    async def handle_query(
        self,
        db: Session,
        query: str,
        conversation_id: Optional[str] = None,
        operator_id: str = "operator-console",
        category_filter: Optional[str] = None,
    ) -> Dict[str, Any]:
        conv = self.conversation_manager.get_or_create_conversation(
            db, conversation_id=conversation_id, operator_id=operator_id
        )
        history = self.conversation_manager.get_recent_messages(db, conv.id, limit=8)
        self.conversation_manager.append_message(db, conv.id, role="user", content=query)

        # 1. Safety Controller Boundary Check
        blocked_msg = detect_physical_control_request(query)
        if blocked_msg:
            self.conversation_manager.append_message(
                db,
                conv.id,
                role="assistant",
                content=blocked_msg,
                source_types=["safety_controller_policy"],
            )
            return {
                "conversation_id": conv.id,
                "answer": blocked_msg,
                "citations": [],
                "tool_calls": [],
                "source_types": ["safety_controller_policy"],
                "fallback_used": False,
                "safety_notice": "Physical actuation blocked by safety controller boundary.",
            }

        tool_outputs: Dict[str, Any] = {}
        executed_tools: List[Dict[str, Any]] = []
        rag_hits: List[Dict[str, Any]] = []

        # 2. If external LLM is configured, allow native tool/function calling first
        llm_direct_answer: Optional[str] = None
        fallback_used = False
        llm_error_note: Optional[str] = None

        if self.llm_service.is_available():
            msgs = [LLMMessage(role="system", content=SYSTEM_PROMPT)]
            for h in history[-4:]:
                msgs.append(LLMMessage(role=h["role"], content=h["content"]))
            msgs.append(LLMMessage(role="user", content=query))

            first_resp = await self.llm_service.generate(messages=msgs, tools=OPENAI_TOOL_SCHEMAS)
            if first_resp and not first_resp.fallback_used and first_resp.tool_calls:
                msgs.append(
                    LLMMessage(
                        role="assistant",
                        content=first_resp.content or None,
                        tool_calls=[
                            {
                                "id": tc.id,
                                "type": "function",
                                "function": {"name": tc.name, "arguments": json.dumps(tc.arguments)},
                            }
                            for tc in first_resp.tool_calls
                        ],
                    )
                )
                for tc in first_resp.tool_calls:
                    res = self.tool_executor.execute(db, tc.name, tc.arguments)
                    tool_outputs[tc.name] = res
                    executed_tools.append({"tool": tc.name, "arguments": tc.arguments})
                    if tc.name == "search_safety_knowledge_base":
                        rag_hits.extend(res.get("results", []))
                    msgs.append(
                        LLMMessage(
                            role="tool",
                            name=tc.name,
                            tool_call_id=tc.id,
                            content=self.tool_executor.to_json(res),
                        )
                    )
                second_resp = await self.llm_service.generate(messages=msgs)
                if second_resp and not second_resp.fallback_used and second_resp.content:
                    llm_direct_answer = second_resp.content
                elif second_resp and second_resp.error_detail:
                    llm_error_note = second_resp.error_detail
            elif first_resp and not first_resp.fallback_used and first_resp.content and not first_resp.tool_calls:
                # Preserve direct LLM answer while still attaching RAG citations below for traceability
                llm_direct_answer = first_resp.content
            elif first_resp and first_resp.error_detail:
                llm_error_note = first_resp.error_detail

        # 3. Ensure deterministic tool coverage + RAG grounding when not already gathered via tool calls
        if not executed_tools:
            for tool_name, args in self._plan_tools_for_query(query):
                if tool_name == "search_safety_knowledge_base" and category_filter:
                    args["category"] = category_filter
                res = self.tool_executor.execute(db, tool_name, args)
                tool_outputs[tool_name] = res
                executed_tools.append({"tool": tool_name, "arguments": args})
                if tool_name == "search_safety_knowledge_base":
                    rag_hits.extend(res.get("results", []))

        if not rag_hits:
            rag_hits = self.knowledge_service.search_knowledge(
                query=query, top_k=5, category=category_filter
            )

        if llm_direct_answer:
            answer = llm_direct_answer
        else:
            answer, fallback_used, synthesize_err = await self.response_service.synthesize_with_llm(
                query=query,
                history=history,
                tool_outputs=tool_outputs,
                rag_hits=rag_hits,
            )
            if llm_error_note and fallback_used and synthesize_err is None:
                answer = f"> **LLM Fallback Notice:** {llm_error_note}\n\n" + answer

        citations = self.response_service.format_citations(rag_hits)
        source_types = sorted({c["source_classification"] for c in citations})
        if any(k in tool_outputs for k in ("get_factory_safety_summary", "get_zone_occupancy", "get_recent_incidents", "get_sensor_telemetry_and_specs")):
            source_types.append("synthetic_test_fixture")
        if "get_emergency_procedures" in tool_outputs:
            source_types.append("verified_emergency_procedure")

        self.conversation_manager.append_message(
            db,
            conv.id,
            role="assistant",
            content=answer,
            citations=citations,
            tool_calls=executed_tools,
            source_types=sorted(set(source_types)),
        )

        return {
            "conversation_id": conv.id,
            "answer": answer,
            "citations": citations,
            "tool_calls": executed_tools,
            "source_types": sorted(set(source_types)),
            "fallback_used": fallback_used,
            "safety_notice": "Advisory intelligence only; all operational fixtures are synthetic (is_synthetic=true).",
        }
