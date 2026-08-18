"""Extra features for long-dated call timing: trend, RSI, vol, events."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import StrategyConfig
from .events import event_flags
from .features import _ema, _safe_zscore, build_feature_frame, significant_price_action
from .options import iv_proxy, realized_vol


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return (100.0 - (100.0 / (1.0 + rs))).rename("rsi")


def build_leaps_features(prices: dict, config: StrategyConfig | None = None) -> pd.DataFrame:
    config = config or StrategyConfig()
    frame = build_feature_frame(prices, config)
    under = prices[config.universe.underlying].frame.reindex(frame.index)
    frame["ema50"] = _ema(frame["underlying"], 50)
    frame["ema100"] = _ema(frame["underlying"], 100)
    frame["ema200"] = _ema(frame["underlying"], 200)
    frame["above_ema50"] = frame["underlying"] >= frame["ema50"]
    frame["above_ema100"] = frame["underlying"] >= frame["ema100"]
    frame["above_ema200"] = frame["underlying"] >= frame["ema200"]
    frame["rsi14"] = rsi(frame["underlying"], 14)
    frame["hv20"] = realized_vol(frame["underlying"], 20)
    frame["hv60"] = realized_vol(frame["underlying"], 60)
    frame["iv_proxy"] = iv_proxy(frame["underlying"], under["high"], under["low"])
    frame["z_hv60"] = _safe_zscore(frame["hv60"], 126, 40)
    frame["hv60_pct"] = frame["hv60"].rolling(252, min_periods=60).rank(pct=True)
    frame["under_rsi"] = frame["rsi14"]

    tandem_names = [c for c in frame.columns if c.startswith("tandem_")]
    if tandem_names:
        tandem_ret = frame[tandem_names].pct_change()
        basket = tandem_ret.mean(axis=1)
        frame["tandem_5d"] = (1.0 + basket).rolling(5).apply(np.prod, raw=True) - 1.0
        frame["z_tandem_5d"] = _safe_zscore(frame["tandem_5d"], 60, 30)
    else:
        frame["tandem_5d"] = np.nan
        frame["z_tandem_5d"] = np.nan

    under_pa = significant_price_action(
        under,
        lookback=config.pa_vol_lookback,
        sigma=config.pa_sigma,
        volume_spike=config.volume_spike,
    ).add_prefix("under_")
    frame = frame.join(under_pa)
    events = event_flags(frame.index)
    frame = frame.join(events)
    # Failed-breakdown: significant down yesterday, today holds above that low.
    prior_low = under["low"].shift(1)
    frame["panic_reversal"] = (
        frame["under_sig_down"].shift(1).fillna(False).astype(bool)
        & frame["under_volume_spike"].shift(1).fillna(False).astype(bool)
        & (frame["underlying"] > prior_low)
    )
    return frame
