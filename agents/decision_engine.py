from __future__ import annotations

from langchain_core.prompts import PromptTemplate

from domain.models import (
    CampaignMetrics,
    CampaignRecord,
    DecisionThresholds,
    Recommendation,
)

RECOMMENDATION_PROMPT = PromptTemplate.from_template(
    """You are a read-only Meta Ads monitoring agent.

Campaign: {campaign_name}
Metrics: {metrics}
Decision: {decision}
Retrieved playbook context:
{context}

Return a recommendation with problem, evidence, impact, recommended action, confidence,
human-review requirement, and source names. Never claim to modify Meta Ads."""
)


def build_retrieval_query(
    campaign: CampaignRecord,
    metrics: CampaignMetrics,
    thresholds: DecisionThresholds,
) -> str:
    topics = ["Meta Ads campaign optimization read-only recommendation"]
    if campaign.leads == 0:
        topics.append("zero leads tracking attribution")
    if metrics.ctr_percent is None or metrics.ctr_percent < thresholds.low_ctr_percent:
        topics.append("low CTR creative audience")
    if metrics.cpl is None or metrics.cpl > thresholds.target_cpl:
        topics.append("high CPL conversion funnel lead quality")
    if metrics.frequency and metrics.frequency > thresholds.high_frequency:
        topics.append("high frequency creative fatigue")
    return " ".join(topics)


def decide_campaign(
    campaign: CampaignRecord,
    metrics: CampaignMetrics,
    thresholds: DecisionThresholds,
    knowledge_sources: list[str],
) -> Recommendation:
    evidence = _metric_evidence(campaign, metrics, thresholds)

    if campaign.spend >= thresholds.minimum_pause_spend and campaign.leads == 0:
        return Recommendation(
            decision="pause_review",
            severity="critical",
            problem="Meaningful spend has produced no recorded leads.",
            evidence=evidence,
            impact=(
                "Continued delivery may waste budget, or tracking may be under-reporting "
                "results."
            ),
            recommended_action=(
                "Verify lead tracking and CRM reconciliation, then have a human review the "
                "campaign "
                "before any pause or budget decision."
            ),
            confidence=0.96,
            human_review_required=True,
            knowledge_sources=knowledge_sources,
        )

    if metrics.cpl is not None and metrics.cpl >= thresholds.target_cpl * 1.5:
        return Recommendation(
            decision="pause_review",
            severity="critical",
            problem="Cost per lead is materially above the business target.",
            evidence=evidence,
            impact="Lead acquisition may be unprofitable if this level persists.",
            recommended_action=(
                "Reconcile lead quality and attribution, inspect the conversion funnel, and "
                "request "
                "human approval before pausing or changing budget."
            ),
            confidence=0.92,
            human_review_required=True,
            knowledge_sources=knowledge_sources,
        )

    is_scale_candidate = (
        campaign.leads >= thresholds.minimum_scale_leads
        and metrics.cpl is not None
        and metrics.cpl <= thresholds.target_cpl
        and metrics.ctr_percent is not None
        and metrics.ctr_percent >= thresholds.scale_ctr_percent
        and metrics.conversion_rate_percent is not None
        and metrics.conversion_rate_percent >= 5
    )
    if is_scale_candidate:
        return Recommendation(
            decision="scale",
            severity="healthy",
            problem="No material efficiency issue detected; the campaign is a scaling candidate.",
            evidence=evidence,
            impact="Controlled scaling could increase lead volume while efficiency is healthy.",
            recommended_action=(
                "Ask a human operator to validate lead quality and approve a gradual budget "
                "increase, "
                "then monitor CPL and frequency after the change."
            ),
            confidence=0.9,
            human_review_required=True,
            knowledge_sources=knowledge_sources,
        )

    warning_reasons = []
    if metrics.ctr_percent is None or metrics.ctr_percent < thresholds.low_ctr_percent:
        warning_reasons.append("CTR is below the review threshold")
    if metrics.cpl is None or metrics.cpl > thresholds.target_cpl:
        warning_reasons.append("CPL is above target or unavailable")
    if metrics.frequency and metrics.frequency > thresholds.high_frequency:
        warning_reasons.append("frequency indicates possible fatigue")
    if metrics.conversion_rate_percent is not None and metrics.conversion_rate_percent < 5:
        warning_reasons.append("click-to-lead conversion is below 5%")

    if warning_reasons:
        return Recommendation(
            decision="monitor",
            severity="warning",
            problem="; ".join(reason.capitalize() for reason in warning_reasons) + ".",
            evidence=evidence,
            impact="Efficiency may deteriorate without investigation and trend monitoring.",
            recommended_action=(
                "Monitor the next reporting window and inspect creative, audience, tracking, and "
                "post-click conversion before making a manual change."
            ),
            confidence=0.85,
            human_review_required=False,
            knowledge_sources=knowledge_sources,
        )

    return Recommendation(
        decision="keep_running",
        severity="info",
        problem="No critical efficiency or delivery issue was detected.",
        evidence=evidence,
        impact="The campaign can continue collecting data without an immediate intervention.",
        recommended_action="Keep the campaign running and review lead quality in the next cycle.",
        confidence=0.84,
        human_review_required=False,
        knowledge_sources=knowledge_sources,
    )


def render_grounded_prompt(
    campaign: CampaignRecord,
    metrics: CampaignMetrics,
    recommendation: Recommendation,
    context: list[str],
) -> str:
    return RECOMMENDATION_PROMPT.format(
        campaign_name=campaign.campaign_name,
        metrics=metrics.model_dump_json(),
        decision=recommendation.decision,
        context="\n\n".join(context),
    )


def _metric_evidence(
    campaign: CampaignRecord,
    metrics: CampaignMetrics,
    thresholds: DecisionThresholds,
) -> list[str]:
    return [
        f"Spend RM{campaign.spend:,.2f}; leads {campaign.leads}.",
        f"CTR {_format_percent(metrics.ctr_percent)}; CPC {_format_currency(metrics.cpc)}.",
        f"CPL {_format_currency(metrics.cpl)} versus RM{thresholds.target_cpl:,.2f} target.",
        f"Conversion rate {_format_percent(metrics.conversion_rate_percent)}; "
        f"frequency {_format_number(metrics.frequency)}.",
    ]


def _format_currency(value: float | None) -> str:
    return "unavailable" if value is None else f"RM{value:,.2f}"


def _format_percent(value: float | None) -> str:
    return "unavailable" if value is None else f"{value:.2f}%"


def _format_number(value: float | None) -> str:
    return "unavailable" if value is None else f"{value:.2f}"
