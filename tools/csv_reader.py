from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from io import BytesIO, StringIO
from pathlib import Path
from typing import IO, Any

import pandas as pd

from domain.models import CampaignRecord

COLUMN_ALIASES = {
    "campaign_id": ("campaign_id", "campaign id"),
    "campaign_name": ("campaign_name", "campaign name"),
    "report_date": ("report_date", "reporting starts", "date"),
    "spend": ("spend", "amount spent (myr)", "amount spent"),
    "impressions": ("impressions",),
    "clicks": ("clicks", "link clicks"),
    "leads": ("leads", "results"),
    "reach": ("reach",),
    "frequency": ("frequency",),
}

REQUIRED_FIELDS = {"campaign_name", "spend", "impressions", "clicks", "leads"}


def read_campaign_csv(
    source: str | Path | bytes | IO[str] | IO[bytes],
) -> list[CampaignRecord]:
    frame = pd.read_csv(_coerce_source(source))
    if frame.empty:
        raise ValueError("CSV contains no campaign rows.")

    columns = _resolve_columns(frame.columns)
    missing = REQUIRED_FIELDS - columns.keys()
    if missing:
        raise ValueError(f"CSV is missing required columns: {', '.join(sorted(missing))}.")

    records = []
    for index, row in frame.iterrows():
        campaign_name = str(row[columns["campaign_name"]]).strip()
        campaign_id = _optional_value(row, columns, "campaign_id") or f"campaign-{index + 1}"
        records.append(
            CampaignRecord(
                campaign_id=str(campaign_id),
                campaign_name=campaign_name,
                report_date=_parse_date(_optional_value(row, columns, "report_date")),
                spend=_number(row[columns["spend"]]),
                impressions=int(_number(row[columns["impressions"]])),
                clicks=int(_number(row[columns["clicks"]])),
                leads=int(_number(row[columns["leads"]])),
                reach=_optional_int(row, columns, "reach"),
                frequency=_optional_float(row, columns, "frequency"),
            )
        )
    return records


def _coerce_source(source: str | Path | bytes | IO[str] | IO[bytes]) -> Any:
    if isinstance(source, bytes):
        return BytesIO(source)
    if isinstance(source, str) and "\n" in source:
        return StringIO(source)
    return source


def _resolve_columns(columns: Any) -> dict[str, str]:
    normalized = {str(column).strip().lower(): str(column) for column in columns}
    resolved = {}
    for field, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in normalized:
                resolved[field] = normalized[alias]
                break
    return resolved


def _optional_value(row: Any, columns: Mapping[str, str], field: str) -> Any | None:
    column = columns.get(field)
    if not column or pd.isna(row[column]):
        return None
    return row[column]


def _optional_int(row: Any, columns: Mapping[str, str], field: str) -> int | None:
    value = _optional_value(row, columns, field)
    return int(_number(value)) if value is not None else None


def _optional_float(row: Any, columns: Mapping[str, str], field: str) -> float | None:
    value = _optional_value(row, columns, field)
    return _number(value) if value is not None else None


def _number(value: Any) -> float:
    if isinstance(value, str):
        value = value.replace("RM", "").replace(",", "").strip()
    return float(value)


def _parse_date(value: Any | None) -> date:
    if value is None:
        return date.today()
    return pd.to_datetime(value).date()
