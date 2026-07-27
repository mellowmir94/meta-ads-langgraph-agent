from io import StringIO

import pytest

from tools.csv_reader import read_campaign_csv


def test_reads_normalized_campaign_csv() -> None:
    records = read_campaign_csv(
        StringIO(
            "campaign_id,campaign_name,spend,impressions,clicks,leads,reach\n"
            "1,Lead Gen,100,4000,80,5,2000\n"
        )
    )

    assert len(records) == 1
    assert records[0].campaign_name == "Lead Gen"
    assert records[0].frequency == 2.0


def test_reads_meta_ads_export_aliases() -> None:
    records = read_campaign_csv(
        StringIO(
            "Campaign name,Amount spent (MYR),Impressions,Link clicks,Results\n"
            "Retargeting,RM120.50,5000,75,6\n"
        )
    )

    assert records[0].spend == 120.5
    assert records[0].clicks == 75


def test_rejects_missing_required_columns() -> None:
    with pytest.raises(ValueError, match="missing required columns"):
        read_campaign_csv(StringIO("campaign_name,spend\nLead Gen,100\n"))
