"""Service dependency container wiring Qdrant, RAG, DB domain services, and Agent."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from app.agents.operator_agent import AgniOperatorAgent
from app.core.config import Settings, get_settings
from app.rag.qdrant_store import QdrantKnowledgeStore
from app.rag.retriever import RAGRetrieverService
from app.services.conversation_service import ConversationManager
from app.services.factory_service import FactoryStatusService
from app.services.gateway_client import GatewayStateClient
from app.services.incident_service import IncidentAnalysisService
from app.services.knowledge_service import KnowledgeBaseService
from app.services.llm_service import LLMService
from app.services.response_service import ResponseGenerationService
from app.services.sensor_service import SensorInformationService


@dataclass
class ServiceContainer:
    settings: Settings
    qdrant_store: QdrantKnowledgeStore
    retriever: RAGRetrieverService
    knowledge_service: KnowledgeBaseService
    sensor_service: SensorInformationService
    incident_service: IncidentAnalysisService
    factory_service: FactoryStatusService
    conversation_manager: ConversationManager
    gateway_client: GatewayStateClient
    llm_service: LLMService
    response_service: ResponseGenerationService
    agent: AgniOperatorAgent


@lru_cache
def get_container() -> ServiceContainer:
    settings = get_settings()
    qdrant_store = QdrantKnowledgeStore(settings)
    retriever = RAGRetrieverService(settings, store=qdrant_store)
    knowledge_service = KnowledgeBaseService(settings, retriever=retriever)
    sensor_service = SensorInformationService(knowledge_service=knowledge_service)
    incident_service = IncidentAnalysisService(knowledge_service=knowledge_service)
    factory_service = FactoryStatusService()
    conversation_manager = ConversationManager()
    gateway_client = GatewayStateClient(settings)
    llm_service = LLMService(settings)
    response_service = ResponseGenerationService(llm_service=llm_service)
    agent = AgniOperatorAgent(
        llm_service=llm_service,
        knowledge_service=knowledge_service,
        sensor_service=sensor_service,
        incident_service=incident_service,
        factory_service=factory_service,
        conversation_manager=conversation_manager,
        response_service=response_service,
        gateway_client=gateway_client,
    )
    return ServiceContainer(
        settings=settings,
        qdrant_store=qdrant_store,
        retriever=retriever,
        knowledge_service=knowledge_service,
        sensor_service=sensor_service,
        incident_service=incident_service,
        factory_service=factory_service,
        conversation_manager=conversation_manager,
        gateway_client=gateway_client,
        llm_service=llm_service,
        response_service=response_service,
        agent=agent,
    )
