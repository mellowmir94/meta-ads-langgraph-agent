from domain.models import CampaignRecord
from tools.metrics import calculate_metrics


def test_calculates_meta_ads_metrics() -> None:
    metrics = calculate_metrics(
        CampaignRecord(
            campaign_id="1",
            campaign_name="Lead Gen",
            spend=100,
            impressions=4000,
            clicks=80,
            leads=5,
        )
    )

    assert metrics.ctr_percent == 2.0
    assert metrics.cpc == 1.25
    assert metrics.cpm == 25.0
    assert metrics.cpl == 20.0
    assert metrics.conversion_rate_percent == 6.25


def test_zero_denominators_return_none() -> None:
    metrics = calculate_metrics(
        CampaignRecord(
            campaign_id="1",
            campaign_name="No Delivery",
            spend=0,
            impressions=0,
            clicks=0,
            leads=0,
        )
    )

    assert metrics.ctr_percent is None
    assert metrics.cpc is None
    assert metrics.cpm is None
    assert metrics.cpl is None
