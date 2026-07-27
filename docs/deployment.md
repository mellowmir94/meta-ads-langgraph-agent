# Deployment Guide

## Recommended Interview Deployment

Use Streamlit Community Cloud for the public portfolio demo. It deploys directly from GitHub and the
sample mode works without secrets.

1. Push the finished branch to GitHub and merge it into `main`.
2. Sign in at `https://share.streamlit.io` with GitHub.
3. Create an app from `mellowmir94/meta-ads-langgraph-agent`.
4. Select branch `main` and entrypoint `streamlit_app.py`.
5. Select Python 3.12 in Advanced settings.
6. Choose a clear subdomain such as `meta-ads-ai-monitor` if available.
7. Deploy and verify all five tabs using sample mode.

Do not add secrets for the first deployment. The deterministic demo, RAG, graph routing, history,
and Telegram preview work without them.

## Optional Secrets

Add these through Streamlit's secrets interface only when optional integrations are required:

```toml
LLM_PROVIDER = "gemini"
LLM_MODEL = "gemini-3.1-flash-lite"
GEMINI_API_KEY = "..."
LANGSMITH_TRACING = "true"
LANGSMITH_API_KEY = "..."
LANGSMITH_PROJECT = "meta-ads-langgraph-agent"
```

Never commit `.streamlit/secrets.toml`.

## Storage Limitation

SQLite on Streamlit Community Cloud is ephemeral. It is suitable for a demo session, not durable
production history. Use PostgreSQL or Supabase for durable multi-user deployment.

## Docker

```powershell
docker build -t meta-ads-langgraph-agent .
docker run --rm -p 8501:8501 meta-ads-langgraph-agent
```

Open `http://localhost:8501`.

## Deployment Verification

- sample data loads without secrets
- all KPI values render without truncation
- campaign drilldown changes the recommendation
- agent logic shows the correct conditional path
- RAG evidence shows source names
- run history stores and exports records
- optional Gemini control is disabled when no provider key exists
- no secrets appear in logs or UI
