from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict


class MonitoringState(TypedDict, total=False):
    run_id: str
    raw_campaign: dict[str, object]
    thresholds: dict[str, object]
    campaign: dict[str, object]
    metrics: dict[str, object]
    retrieval_query: str
    knowledge_context: list[str]
    knowledge_sources: list[str]
    recommendation: dict[str, object]
    route: Literal["human_review", "finalize"]
    notification_preview: str
    workflow_steps: Annotated[list[str], operator.add]
