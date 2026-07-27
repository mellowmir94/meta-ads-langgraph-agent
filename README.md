# Meta Ads LangGraph Agent

[![CI](https://github.com/mellowmir94/meta-ads-langgraph-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/mellowmir94/meta-ads-langgraph-agent/actions/workflows/ci.yml)

Read-only AI monitoring agent that converts Meta Ads campaign data into auditable performance
decisions: **Scale**, **Keep Running**, **Monitor**, or **Pause Review**.

The project is designed as an interviewer-ready AI engineering demo. It combines deterministic
business logic with LangChain tools and retrieval, LangGraph orchestration, SQLite persistence,
LangSmith tracing and evaluations, an optional Gemini explanation, and a Streamlit operations UI.

## Run the Demo

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run streamlit_app.py --server.port 8502
```

Open `http://localhost:8502`. The sample portfolio works without an API key.

## What the Demo Proves

- Validates manual or Meta Ads CSV input with Pydantic.
- Calculates CTR, CPC, CPM, CPL, conversion rate, and frequency deterministically.
- Exposes metric functions as LangChain tools.
- Retrieves grounded context from version-controlled optimization playbooks.
- Executes a stateful LangGraph workflow with conditional routing.
- Routes high-impact recommendations through a human approval gate.
- Stores run history in SQLite and supports JSON export.
- Prepares a Telegram notification without sending automatically.
- Traces the workflow to LangSmith when tracing is enabled.
- Optionally asks Gemini to explain the existing decision; the LLM does not make the decision.

## Architecture

```mermaid
flowchart LR
    A[CSV or manual input] --> B[Pydantic validation]
    B --> C[LangChain metric tools]
    C --> D[RAG playbook retrieval]
    D --> E[LangGraph decision engine]
    E -->|Scale or Pause Review| F[Human approval gate]
    E -->|Monitor or Keep Running| G[Recommendation]
    F --> G
    G --> H[(SQLite history)]
    G --> I[Telegram preview]
    G -. optional .-> J[Gemini explanation]
    E -. traces .-> K[LangSmith]
```

The deterministic layer owns metrics, thresholds, routing, and safety. The optional LLM layer can
explain a grounded result but cannot change the decision or modify Meta Ads.

See [Architecture](docs/architecture.md) and [Decision Policy](docs/decision-policy.md).

## Decision Policy

| Decision | Key evidence | Human review |
|---|---|---|
| Scale | At least 10 leads, CPL at/below target, CTR at least 1.5%, conversion at least 5% | Required |
| Keep Running | No material warning or critical condition | Not required |
| Monitor | Low CTR, CPL above target, high frequency, or weak conversion | Not required |
| Pause Review | At least RM100 spend with zero leads, or CPL at least 1.5x target | Required |

These thresholds are configurable in the UI. A recommendation never triggers a Meta Ads write
operation.

## Input Options

The app accepts:

- built-in portfolio sample data
- a normalized campaign CSV
- common Meta Ads export columns such as `Campaign name`, `Amount spent (MYR)`, `Link clicks`, and
  `Results`
- one manually entered campaign

Normalized CSV schema:

```csv
campaign_id,campaign_name,report_date,spend,impressions,clicks,leads,reach,frequency
cmp-001,KL Cleaning Leads,2026-07-26,420,18000,420,21,9200,1.96
```

## Configuration

Copy `.env.example` to `.env`. The demo does not require secrets unless optional integrations are
used.

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=
LLM_MODEL=gemini-3.1-flash-lite

LANGSMITH_TRACING=false
LANGSMITH_API_KEY=
LANGSMITH_PROJECT=meta-ads-langgraph-agent

TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
```

Never commit `.env` or deployment secrets.

## Verification

```powershell
python -m ruff check .
python -m pytest -q
python -m evaluations.run_code_eval
python -m workflows.production_check
```

GitHub Actions runs the same quality gates on Python 3.12.

## Deployment

For interviews, deploy the public demo to Streamlit Community Cloud and keep secrets disabled unless
the optional integrations are needed. The app is also Docker-ready.

See [Deployment Guide](docs/deployment.md) and [Interview Demo Script](docs/interview-demo.md).

## Safety Contract

- No automatic campaign pauses.
- No automatic budget edits.
- No automatic ad, ad set, or creative mutations.
- Scale and Pause Review decisions require human approval.
- Recommendations always include problem, evidence, impact, and action.
- Provider and notification credentials are never logged or committed.

## Honest Production Boundary

This portfolio version analyzes CSV or manual data and uses local SQLite storage. A production
rollout would replace CSV ingestion with a read-only Meta Marketing API connector, move persistence
to PostgreSQL, add authentication, and run scheduled jobs. These boundaries are explicit so the
demo does not claim integrations it has not executed.

## Related Portfolio Repositories

- [Production Agent Monitoring](https://github.com/mellowmir94/production-agent-monitoring) - cost,
  product, quality, and security monitoring concepts.
- [LangSmith Essentials Observability](https://github.com/mellowmir94/langsmith-essentials-observability)
  - traces, datasets, experiments, feedback, and sub-agent observability.

## Course Documentation

- [Module 0 - Python Setup](docs/module-0-python-setup.md)
- [Module 1 - Observability](docs/module-1-observability.md)
- [Module 2 - Evaluation](docs/module-2-evaluation.md)
- [Module 3 - Moving Towards Production](docs/module-3-production.md)
- [Phase 1 Architecture](docs/phase-1-architecture.md)
