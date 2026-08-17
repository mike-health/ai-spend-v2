from __future__ import annotations

from datetime import datetime

import pandas as pd

from tesla_dislocation.data import _yahoo_query, looks_daily


def test_yahoo_query_uses_daily_period_window():
    url = _yahoo_query("TSLL", datetime(2022, 8, 1), datetime(2026, 8, 17))
    assert "interval=1d" in url
    assert "period1=" in url
    assert "period2=" in url
    assert "range=" not in url


def test_looks_daily_rejects_monthly_index():
    idx = pd.date_range("2022-01-01", periods=40, freq="MS")
    frame = pd.DataFrame({"close": range(40)}, index=idx)
    assert looks_daily(frame) is False


def test_looks_daily_accepts_business_days():
    idx = pd.bdate_range("2022-01-03", periods=400)
    frame = pd.DataFrame({"close": range(400)}, index=idx)
    assert looks_daily(frame) is True
