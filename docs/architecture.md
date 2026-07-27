# Architecture

## Design Principle

Use deterministic code for facts and policy; use an LLM only for optional explanation.

This boundary prevents model outages, prompt changes, or hallucinations from changing campaign
metrics and operational decisions.

## Runtime Flow

1. `tools/csv_reader.py` maps normalized or common Meta Ads export columns.
2. `domain/models.py` validates campaign data and decision configuration.
3. `tools/metrics.py` calculates metrics and exposes LangChain tools.
4. `rag/retriever.py` retrieves the most relevant version-controlled playbooks.
5. `workflows/campaign_graph.py` executes the LangGraph nodes and conditional route.
6. `agents/decision_engine.py` applies transparent thresholds and creates a structured decision.
7. High-impact decisions pass through `human_review_node`.
8. `database/repository.py` stores the complete result in SQLite.
9. `notifications/telegram.py` builds a notification preview; sending is always explicit.
10. LangSmith captures the parent workflow and graph node traces when enabled.

## LangGraph State

`MonitoringState` carries:

- raw and validated campaign data
- configurable thresholds
- calculated metrics
- retrieval query and knowledge context
- structured recommendation
- conditional route
- notification preview
- append-only list of executed workflow steps

The graph uses an in-memory checkpointer per invocation. Business run history is durable in SQLite.
For a multi-user deployment, use a PostgreSQL LangGraph checkpointer and PostgreSQL application
repository.

## RAG Choice

The portfolio knowledge base is intentionally small and uses transparent lexical retrieval over
LangChain `Document` objects. This avoids embedding cost and lets an interviewer inspect exactly why
a document matched. A larger knowledge base would use an embedding model and vector database with
retrieval evaluation.

## Failure Boundaries

- Invalid CSV data fails before graph execution.
- Divide-by-zero metrics return `None`, not misleading zero values.
- Empty knowledge storage fails clearly during startup or analysis.
- Gemini failure does not affect the deterministic recommendation.
- SQLite history failure does not permit any Meta Ads mutation.
- Telegram is never called by the analysis workflow automatically.
