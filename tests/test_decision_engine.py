from agents.decision_engine import decide_campaign
from domain.models import CampaignMetrics, CampaignRecord, DecisionThresholds
from tools.metrics import calculate_metrics


def _campaign(**overrides: object) -> CampaignRecord:
    values = {
        "campaign_id": "1",
        "campaign_name": "Lead Gen",
        "spend": 100,
        "impressions": 4000,
        "clicks": 80,
        "leads": 5,
        "frequency": 2.0,
    }
    values.update(overrides)
    return CampaignRecord.model_validate(values)


def _decision(campaign: CampaignRecord):
    return decide_campaign(
        campaign,
        calculate_metrics(campaign),
        DecisionThresholds(),
        ["campaign_playbook.md"],
    )


def test_keeps_healthy_campaign_running() -> None:
    recommendation = _decision(_campaign())

    assert recommendation.decision == "keep_running"
    assert recommendation.human_review_required is False


def test_scales_only_with_volume_and_efficiency() -> None:
    recommendation = _decision(_campaign(spend=400, clicks=400, leads=20, impressions=18000))

    assert recommendation.decision == "scale"
    assert recommendation.human_review_required is True


def test_zero_leads_requires_human_pause_review() -> None:
    recommendation = _decision(_campaign(spend=135, leads=0))

    assert recommendation.decision == "pause_review"
    assert recommendation.human_review_required is True
    assert "tracking" in recommendation.recommended_action.lower()


def test_low_ctr_routes_to_monitor() -> None:
    campaign = _campaign(spend=40, impressions=10000, clicks=50, leads=2)
    recommendation = _decision(campaign)

    assert recommendation.decision == "monitor"


def test_handles_zero_delivery_without_crashing() -> None:
    campaign = _campaign(spend=0, impressions=0, clicks=0, leads=0, frequency=None)
    metrics = calculate_metrics(campaign)
    recommendation = decide_campaign(
        campaign, metrics, DecisionThresholds(), ["meta_ads_best_practices.md"]
    )

    assert isinstance(metrics, CampaignMetrics)
    assert recommendation.decision == "monitor"
