from __future__ import annotations

from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langsmith import traceable

from agents.decision_engine import build_retrieval_query, decide_campaign
from database.repository import AnalysisRepository
from domain.models import (
    AnalysisResult,
    CampaignMetrics,
    CampaignRecord,
    DecisionThresholds,
    Recommendation,
)
from notifications.telegram import format_telegram_summary_parts
from rag.retriever import KnowledgeRetriever, load_knowledge_documents
from tools.metrics import calculate_metrics
from workflows.state import MonitoringState


def validate_campaign_node(state: MonitoringState) -> MonitoringState:
    campaign = CampaignRecord.model_validate(state["raw_campaign"])
    return {"campaign": campaign.model_dump(mode="json"), "workflow_steps": ["validate_input"]}


def calculate_metrics_node(state: MonitoringState) -> MonitoringState:
    campaign = CampaignRecord.model_validate(state["campaign"])
    metrics = calculate_metrics(campaign)
    return {"metrics": metrics.model_dump(), "workflow_steps": ["calculate_metrics"]}


def retrieve_knowledge_node(state: MonitoringState) -> MonitoringState:
    campaign = CampaignRecord.model_validate(state["campaign"])
    metrics = CampaignMetrics.model_validate(state["metrics"])
    thresholds = DecisionThresholds.model_validate(state["thresholds"])
    query = build_retrieval_query(campaign, metrics, thresholds)
    retriever = KnowledgeRetriever(documents=load_knowledge_documents(), k=3)
    documents = retriever.invoke(query)
    return {
        "retrieval_query": query,
        "knowledge_context": [document.page_content for document in documents],
        "knowledge_sources": [str(document.metadata["source"]) for document in documents],
        "workflow_steps": ["retrieve_playbook_context"],
    }


def decision_node(state: MonitoringState) -> MonitoringState:
    campaign = CampaignRecord.model_validate(state["campaign"])
    metrics = CampaignMetrics.model_validate(state["metrics"])
    thresholds = DecisionThresholds.model_validate(state["thresholds"])
    recommendation = decide_campaign(
        campaign,
        metrics,
        thresholds,
        state.get("knowledge_sources", []),
    )
    route = "human_review" if recommendation.human_review_required else "finalize"
    return {
        "recommendation": recommendation.model_dump(),
        "route": route,
        "workflow_steps": ["apply_decision_rules"],
    }


def route_decision(state: MonitoringState) -> str:
    return state["route"]


def human_review_node(state: MonitoringState) -> MonitoringState:
    return {"workflow_steps": ["human_approval_gate"]}


def finalize_node(state: MonitoringState) -> MonitoringState:
    campaign = CampaignRecord.model_validate(state["campaign"])
    metrics = CampaignMetrics.model_validate(state["metrics"])
    recommendation = Recommendation.model_validate(state["recommendation"])
    preview = format_telegram_summary_parts(campaign, metrics, recommendation)
    return {"notification_preview": preview, "workflow_steps": ["prepare_notification"]}


def build_monitoring_graph():
    builder = StateGraph(MonitoringState)
    builder.add_node("validate_input", validate_campaign_node)
    builder.add_node("calculate_metrics", calculate_metrics_node)
    builder.add_node("retrieve_knowledge", retrieve_knowledge_node)
    builder.add_node("decision_engine", decision_node)
    builder.add_node("human_review", human_review_node)
    builder.add_node("finalize", finalize_node)

    builder.add_edge(START, "validate_input")
    builder.add_edge("validate_input", "calculate_metrics")
    builder.add_edge("calculate_metrics", "retrieve_knowledge")
    builder.add_edge("retrieve_knowledge", "decision_engine")
    builder.add_conditional_edges(
        "decision_engine",
        route_decision,
        {"human_review": "human_review", "finalize": "finalize"},
    )
    builder.add_edge("human_review", "finalize")
    builder.add_edge("finalize", END)
    return builder.compile(checkpointer=InMemorySaver())


@traceable(name="meta_ads_monitoring_workflow", run_type="chain")
def analyze_campaign(
    campaign: CampaignRecord,
    thresholds: DecisionThresholds | None = None,
    repository: AnalysisRepository | None = None,
    thread_id: str | None = None,
) -> AnalysisResult:
    run_id = str(uuid4())
    graph = build_monitoring_graph()
    state = graph.invoke(
        {
            "run_id": run_id,
            "raw_campaign": campaign.model_dump(mode="json"),
            "thresholds": (thresholds or DecisionThresholds()).model_dump(),
            "workflow_steps": [],
        },
        config={"configurable": {"thread_id": thread_id or run_id}},
    )
    result = AnalysisResult(
        run_id=run_id,
        campaign=CampaignRecord.model_validate(state["campaign"]),
        metrics=CampaignMetrics.model_validate(state["metrics"]),
        recommendation=Recommendation.model_validate(state["recommendation"]),
        workflow_steps=state["workflow_steps"],
        notification_preview=state["notification_preview"],
    )
    if repository:
        repository.save(result)
    return result
