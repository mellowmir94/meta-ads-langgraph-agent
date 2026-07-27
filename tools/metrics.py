from __future__ import annotations

from langchain_core.tools import tool

from domain.models import CampaignMetrics, CampaignRecord


def safe_divide(numerator: float, denominator: float) -> float | None:
    if denominator == 0:
        return None
    return round(numerator / denominator, 2)


def safe_percent(numerator: float, denominator: float) -> float | None:
    result = safe_divide(numerator * 100, denominator)
    return result


def calculate_metrics(campaign: CampaignRecord) -> CampaignMetrics:
    return CampaignMetrics(
        ctr_percent=safe_percent(campaign.clicks, campaign.impressions),
        cpc=safe_divide(campaign.spend, campaign.clicks),
        cpm=safe_divide(campaign.spend * 1000, campaign.impressions),
        cpl=safe_divide(campaign.spend, campaign.leads),
        conversion_rate_percent=safe_percent(campaign.leads, campaign.clicks),
        frequency=campaign.frequency,
    )


@tool
def calculate_ctr(clicks: int, impressions: int) -> float | None:
    """Calculate click-through rate as a percentage."""
    return safe_percent(clicks, impressions)


@tool
def calculate_cpc(spend: float, clicks: int) -> float | None:
    """Calculate cost per click."""
    return safe_divide(spend, clicks)


@tool
def calculate_cpm(spend: float, impressions: int) -> float | None:
    """Calculate cost per one thousand impressions."""
    return safe_divide(spend * 1000, impressions)


@tool
def calculate_cpl(spend: float, leads: int) -> float | None:
    """Calculate cost per lead."""
    return safe_divide(spend, leads)


META_ADS_METRIC_TOOLS = [calculate_ctr, calculate_cpc, calculate_cpm, calculate_cpl]
