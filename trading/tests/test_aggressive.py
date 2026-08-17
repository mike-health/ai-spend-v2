from __future__ import annotations

import pandas as pd

from tesla_dislocation.aggressive import AGGRESSIVE, _gap_15, sleeve_return
from tesla_dislocation.leaps_backtest import LeapsResult, LeapsTrade
from tesla_dislocation.leaps_strategies import _leverage_gap
from tesla_dislocation.options import bs_call, strike_for_delta


def test_short_dated_call_is_much_cheaper_than_leaps():
    spot, sigma, rate = 200.0, 0.55, 0.045
    k_short = strike_for_delta(spot, 21 / 365.25, rate, sigma, 0.50)
    k_long = strike_for_delta(spot, 1.5, rate, sigma, 0.70)
    short = bs_call(spot, k_short, 21 / 365.25, rate, sigma)
    long = bs_call(spot, k_long, 1.5, rate, sigma)
    assert short < long * 0.35


def test_aggressive_book_has_tsll_and_short_calls():
    vehicles = {algo.vehicle for algo in AGGRESSIVE}
    assert vehicles == {"tsll", "call"}
    assert any(algo.tenor_days == 7 for algo in AGGRESSIVE if algo.vehicle == "call")


def test_sleeve_return_scales_a_single_trade():
    trade = LeapsTrade(
        entry_date="2024-01-02",
        exit_date="2024-01-05",
        spot_entry=1,
        spot_exit=1,
        strike=1,
        premium_in=1,
        premium_out=2,
        bars=2,
        net_return=1.0,
        reason="x",
        iv_in=0.5,
    )
    result = LeapsResult(name="t", title="t", thesis="", equity=pd.Series(dtype=float), trades=[trade])
    assert abs(sleeve_return(result, 0.25) - 0.25) < 1e-9


def test_gap_15_is_easier_than_gap_2():
    row = pd.Series({"z_leverage_gap": -1.6, "pre_earnings": False})
    assert _gap_15(row) is True
    assert _leverage_gap(row) is False
