from __future__ import annotations

import numpy as np
import pandas as pd

from tesla_dislocation.data import PriceFrame
from tesla_dislocation.discover import rank_entry_algorithms
from tesla_dislocation.leaps_backtest import LeapsResult, run_leaps_algo
from tesla_dislocation.leaps_features import build_leaps_features, rsi
from tesla_dislocation.leaps_strategies import algorithm_by_name
from tesla_dislocation.config import StrategyConfig, UniverseConfig


def test_rsi_bounds():
    idx = pd.bdate_range("2022-01-03", periods=40)
    close = pd.Series(np.linspace(100, 80, 40), index=idx)
    values = rsi(close)
    assert values.dropna().between(0, 100).all()
    assert values.iloc[-1] < 30


def _synth_prices(n: int = 260) -> dict:
    idx = pd.bdate_range("2022-01-03", periods=n)
    rng = np.random.default_rng(3)
    r = rng.normal(0.001, 0.02, size=n)
    r[80] = -0.09
    r[81] = -0.04
    under = 200 * np.cumprod(1 + r)
    deriv = 40 * np.cumprod(1 + 2 * r)
    deriv[80] *= 0.82
    qqq = 300 * np.cumprod(1 + 0.5 * r)

    def ohlc(close: np.ndarray) -> pd.DataFrame:
        close_s = pd.Series(close, index=idx)
        return pd.DataFrame(
            {
                "open": close_s.shift(1).fillna(close_s.iloc[0]),
                "high": close_s * 1.02,
                "low": close_s * 0.98,
                "close": close_s,
                "volume": 1_500_000,
            }
        )

    return {
        "TSLA": PriceFrame("TSLA", ohlc(under)),
        "TSLL": PriceFrame("TSLL", ohlc(deriv)),
        "QQQ": PriceFrame("QQQ", ohlc(qqq)),
    }


def test_always_in_leaps_stays_invested():
    prices = _synth_prices()
    features = build_leaps_features(prices, StrategyConfig(universe=UniverseConfig(tandem=("QQQ",))))
    result = run_leaps_algo(features, prices, algorithm_by_name("always_in_leaps"))
    assert result.metrics["trade_count"] >= 1
    assert result.equity.min() > 0


def test_rank_skips_baseline_and_prefers_more_return():
    def fake(name: str, total: float, trades: float) -> LeapsResult:
        return LeapsResult(
            name=name,
            title=name,
            thesis="",
            equity=pd.Series(dtype=float),
            metrics={"total_return": total, "trade_count": trades, "calmar": 1.0},
        )

    ranked = rank_entry_algorithms(
        [
            fake("always_in_leaps", 9.0, 2),
            fake("a", 0.4, 6),
            fake("b", 0.8, 6),
            fake("c", 2.0, 2),
        ]
    )
    assert ranked[0].name == "c"
    assert [r.name for r in ranked if r.metrics["total_return"] > 0][1] == "b"
    assert "always_in_leaps" not in [r.name for r in ranked]
