from __future__ import annotations

import json
from urllib.request import Request, urlopen

from domain.models import AnalysisResult, CampaignMetrics, CampaignRecord, Recommendation


def format_telegram_summary_parts(
    campaign: CampaignRecord,
    metrics: CampaignMetrics,
    recommendation: Recommendation,
) -> str:
    cpl = "n/a" if metrics.cpl is None else f"RM{metrics.cpl:,.2f}"
    ctr = "n/a" if metrics.ctr_percent is None else f"{metrics.ctr_percent:.2f}%"
    return (
        f"Meta Ads Monitor: {campaign.campaign_name}\n"
        f"Decision: {recommendation.decision.replace('_', ' ').upper()}\n"
        f"Spend: RM{campaign.spend:,.2f} | Leads: {campaign.leads}\n"
        f"CTR: {ctr} | CPL: {cpl}\n"
        f"Action: {recommendation.recommended_action}\n"
        f"Human review: {'required' if recommendation.human_review_required else 'not required'}"
    )


def format_telegram_summary(result: AnalysisResult) -> str:
    return format_telegram_summary_parts(
        result.campaign,
        result.metrics,
        result.recommendation,
    )


def send_telegram_message(token: str, chat_id: str, message: str, timeout: int = 10) -> None:
    """Send an explicitly requested notification; analysis never calls this automatically."""
    payload = json.dumps({"chat_id": chat_id, "text": message}).encode("utf-8")
    request = Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=timeout) as response:  # noqa: S310
        if response.status >= 400:
            raise RuntimeError(f"Telegram API returned HTTP {response.status}.")
