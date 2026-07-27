from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Decision = Literal["scale", "keep_running", "monitor", "pause_review"]
Severity = Literal["healthy", "info", "warning", "critical"]


class CampaignRecord(BaseModel):
    """Normalized daily campaign performance received from CSV or the UI."""

    model_config = ConfigDict(str_strip_whitespace=True)

    campaign_id: str = Field(min_length=1)
    campaign_name: str = Field(min_length=1)
    report_date: date = Field(default_factory=date.today)
    spend: float = Field(ge=0)
    impressions: int = Field(ge=0)
    clicks: int = Field(ge=0)
    leads: int = Field(ge=0)
    reach: int | None = Field(default=None, ge=0)
    frequency: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_derived_inputs(self) -> CampaignRecord:
        if self.reach and self.frequency is None:
            self.frequency = round(self.impressions / self.reach, 2)
        return self


class CampaignMetrics(BaseModel):
    ctr_percent: float | None
    cpc: float | None
    cpm: float | None
    cpl: float | None
    conversion_rate_percent: float | None
    frequency: float | None


class DecisionThresholds(BaseModel):
    target_cpl: float = Field(default=25.0, gt=0)
    low_ctr_percent: float = Field(default=0.8, gt=0)
    scale_ctr_percent: float = Field(default=1.5, gt=0)
    high_frequency: float = Field(default=4.0, gt=0)
    minimum_scale_leads: int = Field(default=10, ge=1)
    minimum_pause_spend: float = Field(default=100.0, ge=0)


class Recommendation(BaseModel):
    decision: Decision
    severity: Severity
    problem: str
    evidence: list[str]
    impact: str
    recommended_action: str
    confidence: float = Field(ge=0, le=1)
    human_review_required: bool
    knowledge_sources: list[str] = Field(default_factory=list)


class AnalysisResult(BaseModel):
    run_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    campaign: CampaignRecord
    metrics: CampaignMetrics
    recommendation: Recommendation
    workflow_steps: list[str]
    notification_preview: str
