from app.demo_service import (
    analyze_portfolio,
    load_sample_campaigns,
    portfolio_summary,
    result_rows,
)
from domain.models import DecisionThresholds


def test_sample_portfolio_exercises_multiple_routes() -> None:
    results = analyze_portfolio(load_sample_campaigns(), DecisionThresholds())

    decisions = {result.recommendation.decision for result in results}
    assert {"scale", "monitor", "pause_review"}.issubset(decisions)


def test_portfolio_summary_reconciles_totals() -> None:
    results = analyze_portfolio(load_sample_campaigns(), DecisionThresholds())
    summary = portfolio_summary(results)

    assert summary["campaigns"] == 4
    assert summary["spend"] == 877.0
    assert summary["leads"] == 31
    assert summary["portfolio_cpl"] == 28.29
    assert len(result_rows(results)) == 4
