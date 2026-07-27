from __future__ import annotations

import os
from datetime import date

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from agents.decision_engine import render_grounded_prompt
from app.config import Settings
from app.demo_service import (
    analyze_portfolio,
    load_sample_campaigns,
    portfolio_summary,
    result_rows,
)
from app.llm_client import create_llm_client
from database.repository import AnalysisRepository
from domain.models import AnalysisResult, CampaignRecord, DecisionThresholds
from rag.retriever import KnowledgeRetriever, load_knowledge_documents
from tools.csv_reader import read_campaign_csv

load_dotenv()

st.set_page_config(
    page_title="Meta Ads AI Monitor",
    page_icon="MA",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --ink: #17202a;
        --muted: #5e6a73;
        --line: #dfe4e8;
        --surface: #ffffff;
        --teal: #087e8b;
        --green: #2e7d5b;
        --amber: #b56a0b;
        --red: #b23a48;
    }
    .stApp { background: #f6f8f9; color: var(--ink); }
    [data-testid="stSidebar"] { background: #eef2f3; border-right: 1px solid var(--line); }
    [data-testid="stMetric"] {
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 6px;
        padding: 14px 16px;
    }
    [data-testid="stMetricLabel"] { color: var(--muted); }
    .status-line {
        display: flex;
        align-items: center;
        gap: 8px;
        color: var(--muted);
        font-size: 0.88rem;
        margin-bottom: 16px;
    }
    .status-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: var(--green);
        display: inline-block;
    }
    .decision {
        border-left: 4px solid var(--teal);
        background: var(--surface);
        padding: 14px 16px;
        border-radius: 4px;
        margin: 8px 0 16px;
    }
    .decision.scale { border-color: var(--green); }
    .decision.monitor { border-color: var(--amber); }
    .decision.pause_review { border-color: var(--red); }
    .decision h3 { margin: 0 0 6px; font-size: 1.05rem; letter-spacing: 0; }
    .decision p { margin: 0; color: var(--muted); }
    .step-row {
        background: var(--surface);
        border-bottom: 1px solid var(--line);
        padding: 10px 12px;
        font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
        font-size: 0.86rem;
    }
    h1, h2, h3 { letter-spacing: 0 !important; }
    .block-container { padding-top: 2rem; max-width: 1440px; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_repository() -> AnalysisRepository:
    return AnalysisRepository()


def load_campaign_input() -> list[CampaignRecord]:
    source = st.sidebar.radio(
        "Data source",
        ("Portfolio sample", "Upload Meta CSV", "Manual campaign"),
    )
    if source == "Portfolio sample":
        st.sidebar.caption("Four campaigns covering healthy, warning, and critical paths.")
        return load_sample_campaigns()

    if source == "Upload Meta CSV":
        uploaded = st.sidebar.file_uploader("Meta Ads CSV export", type=["csv"])
        st.sidebar.download_button(
            "Download CSV template",
            data=(
                "campaign_id,campaign_name,report_date,spend,impressions,clicks,leads,"
                "reach,frequency\n"
            ),
            file_name="meta_ads_template.csv",
            mime="text/csv",
        )
        if uploaded:
            try:
                return read_campaign_csv(uploaded.getvalue())
            except (ValueError, TypeError) as error:
                st.sidebar.error(str(error))
        return []

    campaign_name = st.sidebar.text_input("Campaign name", "Interview Demo Campaign")
    spend = st.sidebar.number_input("Spend (RM)", min_value=0.0, value=100.0, step=10.0)
    impressions = st.sidebar.number_input("Impressions", min_value=0, value=4000, step=100)
    clicks = st.sidebar.number_input("Clicks", min_value=0, value=80, step=5)
    leads = st.sidebar.number_input("Leads", min_value=0, value=5, step=1)
    frequency = st.sidebar.number_input("Frequency", min_value=0.0, value=2.0, step=0.1)
    return [
        CampaignRecord(
            campaign_id="manual-001",
            campaign_name=campaign_name,
            report_date=date.today(),
            spend=spend,
            impressions=impressions,
            clicks=clicks,
            leads=leads,
            frequency=frequency,
        )
    ]


def run_current_portfolio(
    campaigns: list[CampaignRecord],
    thresholds: DecisionThresholds,
) -> None:
    if not campaigns:
        st.session_state.results = []
        return
    with st.spinner("Running LangGraph monitoring workflow..."):
        st.session_state.results = analyze_portfolio(
            campaigns,
            thresholds,
            repository=get_repository(),
        )


def render_summary(results: list[AnalysisResult]) -> None:
    summary = portfolio_summary(results)
    first_row = st.columns(3)
    first_row[0].metric("Campaigns monitored", summary["campaigns"])
    first_row[1].metric("Portfolio spend", f"RM{summary['spend']:,.2f}")
    first_row[2].metric("Leads recorded", summary["leads"])
    cpl = summary["portfolio_cpl"]
    second_row = st.columns(3)
    second_row[0].metric("Portfolio CPL", "n/a" if cpl is None else f"RM{cpl:,.2f}")
    ctr = summary["portfolio_ctr"]
    second_row[1].metric("Portfolio CTR", "n/a" if ctr is None else f"{ctr:.2f}%")
    second_row[2].metric("Human reviews", summary["human_reviews"])


def render_overview(results: list[AnalysisResult], selected: AnalysisResult) -> None:
    left, right = st.columns([1.8, 1])
    with left:
        st.dataframe(
            pd.DataFrame(result_rows(results)),
            width="stretch",
            hide_index=True,
            column_config={
                "Spend (RM)": st.column_config.NumberColumn(format="RM %.2f"),
                "CPC (RM)": st.column_config.NumberColumn(format="RM %.2f"),
                "CPL (RM)": st.column_config.NumberColumn(format="RM %.2f"),
                "CTR (%)": st.column_config.NumberColumn(format="%.2f%%"),
            },
        )
    with right:
        counts = portfolio_summary(results)["decisions"]
        decision_frame = pd.DataFrame(
            {
                "Decision": [key.replace("_", " ").title() for key in counts],
                "Campaigns": list(counts.values()),
            }
        ).set_index("Decision")
        st.bar_chart(decision_frame, color="#087e8b", horizontal=True)

    recommendation = selected.recommendation
    decision_label = recommendation.decision.replace("_", " ").title()
    st.markdown(
        f"""
        <div class="decision {recommendation.decision}">
            <h3>{decision_label} | {recommendation.confidence:.0%} confidence</h3>
            <p>{recommendation.problem}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    detail_columns = st.columns(3)
    with detail_columns[0]:
        st.subheader("Evidence")
        for item in recommendation.evidence:
            st.markdown(f"- {item}")
    with detail_columns[1]:
        st.subheader("Business impact")
        st.write(recommendation.impact)
    with detail_columns[2]:
        st.subheader("Recommended action")
        st.write(recommendation.recommended_action)
        if recommendation.human_review_required:
            st.warning("Human approval required. No Meta Ads changes were made.")
        else:
            st.info("Read-only recommendation. No Meta Ads changes were made.")


def render_agent_logic(selected: AnalysisResult) -> None:
    left, right = st.columns([1, 1])
    with left:
        st.subheader("Executed nodes")
        for index, step in enumerate(selected.workflow_steps, start=1):
            st.markdown(
                f'<div class="step-row">{index:02d} / {step}</div>',
                unsafe_allow_html=True,
            )
    with right:
        st.subheader("Conditional route")
        route = (
            "decision_engine -> human_approval_gate -> notification"
            if selected.recommendation.human_review_required
            else "decision_engine -> notification"
        )
        st.code(route, language="text")
        st.subheader("Telegram preview")
        st.code(selected.notification_preview, language="text")


def render_rag_evidence(selected: AnalysisResult) -> None:
    query_parts = [selected.recommendation.problem, *selected.recommendation.evidence]
    retriever = KnowledgeRetriever(documents=load_knowledge_documents(), k=3)
    documents = retriever.invoke(" ".join(query_parts))
    st.caption(
        f"Retrieval query assembled from the decision evidence. {len(documents)} sources used."
    )
    for document in documents:
        title = document.metadata["title"]
        score = document.metadata["retrieval_score"]
        with st.expander(f"{title} | lexical score {score}"):
            st.markdown(document.page_content)

    with st.expander("Grounded LangChain prompt"):
        st.code(
            render_grounded_prompt(
                selected.campaign,
                selected.metrics,
                selected.recommendation,
                [document.page_content for document in documents],
            ),
            language="text",
        )

    provider_ready = _provider_is_ready()
    if st.button("Generate optional Gemini explanation", disabled=not provider_ready):
        settings = Settings.from_env()
        client = create_llm_client(settings)
        prompt = render_grounded_prompt(
            selected.campaign,
            selected.metrics,
            selected.recommendation,
            [document.page_content for document in documents],
        )
        with st.spinner("Requesting grounded explanation..."):
            try:
                explanation = client.chat(
                    system_prompt=(
                        "Explain the supplied deterministic decision. Stay read-only and do not "
                        "invent metrics or claim campaign changes."
                    ),
                    user_prompt=prompt,
                )
                st.write(explanation)
            except Exception as error:  # provider errors are shown without leaking credentials
                st.error(f"Provider request failed: {type(error).__name__}. Try again later.")
    if not provider_ready:
        st.caption(
            "Optional LLM explanation is disabled because no provider API key is configured."
        )


def render_history() -> None:
    history = get_repository().list_recent(50)
    if not history:
        st.info("No local analysis runs yet.")
        return
    rows = [
        {
            "Time (UTC)": item.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "Run ID": item.run_id[:8],
            "Campaign": item.campaign.campaign_name,
            "Decision": item.recommendation.decision.replace("_", " ").title(),
            "Confidence": item.recommendation.confidence,
        }
        for item in history
    ]
    st.dataframe(
        pd.DataFrame(rows),
        width="stretch",
        hide_index=True,
        column_config={"Confidence": st.column_config.ProgressColumn(min_value=0, max_value=1)},
    )
    st.download_button(
        "Export run history",
        get_repository().export_json(),
        file_name="meta_ads_agent_history.json",
        mime="application/json",
    )


def render_architecture() -> None:
    st.subheader("Production logic")
    st.code(
        """Campaign CSV / Manual Input
        |
        v
Validate with Pydantic -> Calculate deterministic metrics
        |
        v
Retrieve Meta Ads playbook context (LangChain documents)
        |
        v
Decision engine (LangGraph conditional routing)
        |                         |
        | high-impact action      | monitor / keep running
        v                         |
Human approval gate <-------------+
        |
        v
Recommendation -> SQLite history -> Telegram preview -> LangSmith trace""",
        language="text",
    )
    st.markdown(
        "The LLM is optional and can explain an existing decision. Metrics, thresholds, routing, "
        "and safety controls remain deterministic and testable."
    )
    st.subheader("Safety contract")
    st.markdown(
        "- Read-only monitoring only\n"
        "- No automatic pauses, budget edits, ad creation, or deletion\n"
        "- Scale and pause recommendations require human approval\n"
        "- Secrets are read from local or deployment environment variables only"
    )
    tracing_enabled = os.getenv("LANGSMITH_TRACING", "false").lower() == "true"
    st.subheader("Observability")
    st.write(
        f"LangSmith tracing: {'enabled' if tracing_enabled else 'disabled'} | "
        f"project: {os.getenv('LANGSMITH_PROJECT', 'meta-ads-langgraph-agent')}"
    )
    st.link_button("Open LangSmith", "https://smith.langchain.com")


def _provider_is_ready() -> bool:
    provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    key_names = {
        "gemini": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
        "openai": ("OPENAI_API_KEY",),
        "anthropic": ("ANTHROPIC_API_KEY",),
    }
    return any(os.getenv(name) for name in key_names.get(provider, ()))


st.title("Meta Ads AI Monitoring Agent")
st.markdown(
    '<div class="status-line"><span class="status-dot"></span>'
    "Read-only monitoring | deterministic decisions | optional LLM explanation</div>",
    unsafe_allow_html=True,
)

campaigns = load_campaign_input()
st.sidebar.divider()
st.sidebar.subheader("Decision policy")
target_cpl = st.sidebar.number_input("Target CPL (RM)", min_value=1.0, value=25.0, step=1.0)
thresholds = DecisionThresholds(target_cpl=target_cpl)

if st.sidebar.button("Run monitoring agent", type="primary", width="stretch"):
    run_current_portfolio(campaigns, thresholds)

if "results" not in st.session_state and campaigns:
    run_current_portfolio(campaigns, thresholds)

results: list[AnalysisResult] = st.session_state.get("results", [])
if not results:
    st.info("Select a data source and run the monitoring agent.")
    st.stop()

render_summary(results)
st.divider()
selected_name = st.selectbox(
    "Campaign drilldown",
    [result.campaign.campaign_name for result in results],
)
selected = next(result for result in results if result.campaign.campaign_name == selected_name)

overview_tab, logic_tab, rag_tab, history_tab, architecture_tab = st.tabs(
    ("Campaign monitor", "Agent logic", "RAG evidence", "Run history", "Architecture")
)
with overview_tab:
    render_overview(results, selected)
with logic_tab:
    render_agent_logic(selected)
with rag_tab:
    render_rag_evidence(selected)
with history_tab:
    render_history()
with architecture_tab:
    render_architecture()
