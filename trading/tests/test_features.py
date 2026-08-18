from __future__ import annotations

import numpy as np
import pandas as pd

from tesla_dislocation.config import StrategyConfig, UniverseConfig
from tesla_dislocation.features import (
    build_feature_frame,
    compounded_leverage_gap,
    relative_potential,
    rolling_ols_residual,
)


def _price_frame(close: pd.Series, ticker: str):
    from tesla_dislocation.data import PriceFrame

    frame = pd.DataFrame(
        {
            "open": close.shift(1).fillna(close.iloc[0]),
            "high": close * 1.01,
            "low": close * 0.99,
            "close": close,
            "volume": 1_000_000,
        }
    )
    return PriceFrame(ticker, frame)


def test_perfect_leverage_gap_is_near_zero():
    idx = pd.bdate_range("2022-01-03", periods=80)
    rng = np.random.default_rng(0)
    r = rng.normal(0.001, 0.02, size=len(idx))
    under = pd.Series(100 * np.cumprod(1 + r), index=idx)
    deriv = pd.Series(50 * np.cumprod(1 + 2 * r), index=idx)
    gap = compounded_leverage_gap(deriv, under, leverage=2.0, window=10)
    assert gap.dropna().abs().max() < 1e-10


def test_extra_derivative_drop_makes_gap_negative():
    idx = pd.bdate_range("2022-01-03", periods=30)
    under = pd.Series(100.0, index=idx)
    deriv = pd.Series(50.0, index=idx)
    deriv.iloc[-1] = 40.0
    gap = compounded_leverage_gap(deriv, under, leverage=2.0, window=5)
    assert gap.iloc[-1] < -0.15


def test_relative_potential_flags_derivative_undershoot():
    idx = pd.bdate_range("2022-01-03", periods=40)
    under = pd.Series(np.linspace(100, 110, len(idx)), index=idx)
    deriv = pd.Series(np.linspace(50, 55, len(idx)), index=idx)
    deriv.iloc[-5:] = [52, 50, 48, 46, 44]
    rel = relative_potential(deriv, under, span=10)
    assert rel.iloc[-1] < 0


def test_rolling_ols_residual_matches_static_fit_on_window():
    idx = pd.bdate_range("2022-01-03", periods=20)
    x = pd.Series(np.arange(20, dtype=float), index=idx)
    y = 3 + 2 * x
    resid = rolling_ols_residual(y, pd.DataFrame({"x": x}), window=10, min_periods=10)
    assert abs(resid.iloc[-1]) < 1e-8


def test_score_uses_only_past_and_current_bar():
    idx = pd.bdate_range("2022-01-03", periods=120)
    rng = np.random.default_rng(1)
    r = rng.normal(0.0, 0.03, size=len(idx))
    under = pd.Series(200 * np.cumprod(1 + r), index=idx, name="TSLA")
    noise = rng.normal(0.0, 0.005, size=len(idx))
    deriv = pd.Series(40 * np.cumprod(1 + 2 * r + noise), index=idx, name="TSLL")
    qqq = pd.Series(300 * np.cumprod(1 + 0.4 * r), index=idx, name="QQQ")
    prices = {
        "TSLA": _price_frame(under, "TSLA"),
        "TSLL": _price_frame(deriv, "TSLL"),
        "QQQ": _price_frame(qqq, "QQQ"),
    }
    config = StrategyConfig(universe=UniverseConfig(tandem=("QQQ",)), min_periods=20)
    features = build_feature_frame(prices, config)
    midpoint = 80
    past_score = features["score"].iloc[midpoint]
    # Corrupt the future and rebuild; the midpoint score must not change.
    deriv.iloc[-1] *= 0.5
    prices["TSLL"] = _price_frame(deriv, "TSLL")
    features2 = build_feature_frame(prices, config)
    assert np.isclose(features2["score"].iloc[midpoint], past_score, equal_nan=True)
