from database.repository import AnalysisRepository
from domain.models import CampaignRecord
from workflows.campaign_graph import analyze_campaign


def test_graph_runs_all_standard_nodes() -> None:
    result = analyze_campaign(
        CampaignRecord(
            campaign_id="1",
            campaign_name="Lead Gen",
            spend=100,
            impressions=4000,
            clicks=80,
            leads=5,
        )
    )

    assert result.recommendation.decision == "keep_running"
    assert result.workflow_steps == [
        "validate_input",
        "calculate_metrics",
        "retrieve_playbook_context",
        "apply_decision_rules",
        "prepare_notification",
    ]
    assert "KEEP RUNNING" in result.notification_preview


def test_graph_adds_human_gate_for_pause_review() -> None:
    result = analyze_campaign(
        CampaignRecord(
            campaign_id="2",
            campaign_name="No Leads",
            spend=150,
            impressions=8000,
            clicks=60,
            leads=0,
        )
    )

    assert result.recommendation.decision == "pause_review"
    assert "human_approval_gate" in result.workflow_steps


def test_graph_persists_result(tmp_path) -> None:
    repository = AnalysisRepository(tmp_path / "history.sqlite3")
    result = analyze_campaign(
        CampaignRecord(
            campaign_id="1",
            campaign_name="Lead Gen",
            spend=100,
            impressions=4000,
            clicks=80,
            leads=5,
        ),
        repository=repository,
    )

    assert repository.count() == 1
    assert repository.list_recent()[0].run_id == result.run_id
