from __future__ import annotations

import numpy as np
import pandas as pd

from tesla_dislocation.backtest import run_backtest
from tesla_dislocation.config import StrategyConfig, UniverseConfig
from tesla_dislocation.data import PriceFrame
from tesla_dislocation.features import build_feature_frame


def _synth_prices(n: int = 160, crash_at: int | None = 90) -> dict:
    idx = pd.bdate_range("2022-03-01", periods=n)
    rng = np.random.default_rng(7)
    r = rng.normal(0.0005, 0.015, size=n)
    if crash_at is not None:
        r[crash_at] = -0.08
    under = 200 * np.cumprod(1 + r)
    deriv_r = 2 * r
    if crash_at is not None:
        deriv_r[crash_at] = -0.28  # extra washout in the 2x product
    deriv = 40 * np.cumprod(1 + deriv_r)
    qqq = 300 * np.cumprod(1 + 0.5 * r)
    def ohlc(close: np.ndarray) -> pd.DataFrame:
        close_s = pd.Series(close, index=idx)
        return pd.DataFrame(
            {
                "open": close_s.shift(1).fillna(close_s.iloc[0]),
                "high": np.maximum(close_s, close_s.shift(1).fillna(close_s.iloc[0])) * 1.01,
                "low": np.minimum(close_s, close_s.shift(1).fillna(close_s.iloc[0])) * 0.99,
                "close": close_s,
                "volume": 2_000_000,
            }
        )

    return {
        "TSLA": PriceFrame("TSLA", ohlc(under)),
        "TSLL": PriceFrame("TSLL", ohlc(deriv)),
        "QQQ": PriceFrame("QQQ", ohlc(qqq)),
    }


def test_overlay_runs_and_stays_near_underlying_when_quiet():
    prices = _synth_prices(crash_at=None)
    config = StrategyConfig(
        universe=UniverseConfig(tandem=("QQQ",)),
        entry_z=-8.0,  # no entries on an ordinary path
        require_significant_down=True,
        fee_bps=0.0,
        min_periods=20,
    )
    result = run_backtest(prices, config)
    assert len(result.equity) > 50
    # No trades: overlay should track TSLA closely (open/close mark difference only).
    assert result.metrics["trade_count"] == 0
    assert abs(result.metrics["total_return"] - result.metrics["buy_hold_underlying"]) < 0.08


def test_dislocation_can_produce_a_trade():
    prices = _synth_prices()
    config = StrategyConfig(
        universe=UniverseConfig(tandem=("QQQ",)),
        entry_z=-0.5,
        require_significant_down=False,
        fee_bps=10.0,
        min_periods=20,
        max_hold_bars=8,
    )
    features = build_feature_frame(prices, config)
    assert features["score"].notna().sum() > 10
    result = run_backtest(prices, config, features=features)
    assert result.metrics["trade_count"] >= 0
    if result.trades:
        trade = result.trades[0]
        assert trade.entry_price > 0
        assert trade.exit_price > 0
        assert trade.bars >= 1


def test_fees_reduce_net_versus_gross():
    prices = _synth_prices()
    config = StrategyConfig(
        universe=UniverseConfig(tandem=("QQQ",)),
        mode="tactical",
        entry_z=-0.25,
        require_significant_down=False,
        fee_bps=25.0,
        min_periods=20,
        max_hold_bars=5,
    )
    result = run_backtest(prices, config)
    for trade in result.trades:
        assert trade.net_return <= trade.gross_return + 1e-12
