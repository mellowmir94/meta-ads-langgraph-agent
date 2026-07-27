from __future__ import annotations

from collections import Counter
from pathlib import Path

from database.repository import AnalysisRepository
from domain.models import AnalysisResult, CampaignRecord, DecisionThresholds
from tools.csv_reader import read_campaign_csv
from workflows.campaign_graph import analyze_campaign

SAMPLE_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "sample_campaigns.csv"


def load_sample_campaigns() -> list[CampaignRecord]:
    return read_campaign_csv(SAMPLE_DATA_PATH)


def analyze_portfolio(
    campaigns: list[CampaignRecord],
    thresholds: DecisionThresholds,
    repository: AnalysisRepository | None = None,
) -> list[AnalysisResult]:
    return [
        analyze_campaign(campaign, thresholds=thresholds, repository=repository)
        for campaign in campaigns
    ]


def portfolio_summary(results: list[AnalysisResult]) -> dict[str, object]:
    spend = sum(result.campaign.spend for result in results)
    leads = sum(result.campaign.leads for result in results)
    clicks = sum(result.campaign.clicks for result in results)
    impressions = sum(result.campaign.impressions for result in results)
    decisions = Counter(result.recommendation.decision for result in results)
    return {
        "campaigns": len(results),
        "spend": round(spend, 2),
        "leads": leads,
        "portfolio_cpl": round(spend / leads, 2) if leads else None,
        "portfolio_ctr": round(clicks / impressions * 100, 2) if impressions else None,
        "decisions": dict(decisions),
        "human_reviews": sum(
            1 for result in results if result.recommendation.human_review_required
        ),
    }


def result_rows(results: list[AnalysisResult]) -> list[dict[str, object]]:
    return [
        {
            "Campaign": result.campaign.campaign_name,
            "Spend (RM)": result.campaign.spend,
            "Leads": result.campaign.leads,
            "CTR (%)": result.metrics.ctr_percent,
            "CPC (RM)": result.metrics.cpc,
            "CPL (RM)": result.metrics.cpl,
            "Frequency": result.metrics.frequency,
            "Decision": result.recommendation.decision.replace("_", " ").title(),
            "Review": "Required" if result.recommendation.human_review_required else "No",
        }
        for result in results
    ]
