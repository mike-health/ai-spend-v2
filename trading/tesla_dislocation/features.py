"""Dislocation features and significant price-action flags.

All rolling statistics at bar t use data through t only. Signals that trade
the next open therefore have no look-ahead on the fill.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import StrategyConfig, UniverseConfig


def _safe_zscore(series: pd.Series, lookback: int, min_periods: int) -> pd.Series:
    mean = series.rolling(lookback, min_periods=min_periods).mean()
    std = series.rolling(lookback, min_periods=min_periods).std(ddof=1)
    z = (series - mean) / std.replace(0, np.nan)
    return z.replace([np.inf, -np.inf], np.nan)


def _ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False, min_periods=max(3, span // 2)).mean()


def rolling_ols_residual(y: pd.Series, x: pd.DataFrame, window: int, min_periods: int) -> pd.Series:
    """Residual of y ~ 1 + X using a trailing window. No future bars."""
    y_arr = y.to_numpy(dtype=float)
    x_arr = np.column_stack([np.ones(len(y)), x.to_numpy(dtype=float)])
    residual = np.full(len(y), np.nan)
    for i in range(len(y)):
        start = i - window + 1
        if start < 0 or (i + 1 - max(start, 0)) < min_periods:
            continue
        yy = y_arr[start : i + 1]
        xx = x_arr[start : i + 1]
        mask = np.isfinite(yy) & np.isfinite(xx).all(axis=1)
        if mask.sum() < min_periods:
            continue
        yy = yy[mask]
        xx = xx[mask]
        try:
            beta, *_ = np.linalg.lstsq(xx, yy, rcond=None)
        except np.linalg.LinAlgError:
            continue
        residual[i] = yy[-1] - float(xx[-1] @ beta)
    return pd.Series(residual, index=y.index, name="ols_residual")


def compounded_leverage_gap(
    derivative: pd.Series,
    underlying: pd.Series,
    leverage: float,
    window: int,
) -> pd.Series:
    """Actual derivative path versus a perfect daily-reset leveraged path.

    gap_t = P_deriv,t / (P_deriv,t-N * Π (1 + L * r_under)) - 1

    Negative gap means the derivative lagged its theoretical leveraged path
    over the window (cheap versus mechanics-implied potential).
    """
    r_under = underlying.pct_change()
    theoretical_growth = (1.0 + leverage * r_under).rolling(window).apply(
        np.prod, raw=True
    )
    actual_growth = derivative / derivative.shift(window)
    gap = actual_growth / theoretical_growth - 1.0
    return gap.rename("leverage_gap")


def relative_potential(derivative: pd.Series, underlying: pd.Series, span: int) -> pd.Series:
    """How far the derivative is below its trend versus the stock.

    rel = (P_d / EMA_d) / (P_u / EMA_u) - 1

    Negative: the derivative has lost more versus its own trend than the
    stock has — extra cheapness beyond the stock's move.
    """
    d_trend = _ema(derivative, span)
    u_trend = _ema(underlying, span)
    rel = (derivative / d_trend) / (underlying / u_trend) - 1.0
    return rel.rename("rel_potential")


def significant_price_action(
    ohlc: pd.DataFrame,
    lookback: int,
    sigma: float,
    volume_spike: float,
) -> pd.DataFrame:
    """Daily (or weekly) significance flags used as entry confirmation."""
    close = ohlc["close"]
    ret = close.pct_change()
    vol = ret.rolling(lookback, min_periods=max(5, lookback // 2)).std(ddof=1)
    range_pct = (ohlc["high"] - ohlc["low"]) / close.replace(0, np.nan)
    range_vol = range_pct.rolling(lookback, min_periods=max(5, lookback // 2)).std(ddof=1)
    avg_volume = ohlc["volume"].rolling(lookback, min_periods=5).mean()
    prior_close = close.shift(1)
    gap = ohlc["open"] / prior_close - 1.0

    down = ret <= -sigma * vol
    up = ret >= sigma * vol
    wide = range_pct >= (range_pct.rolling(lookback).mean() + sigma * range_vol)
    spike = ohlc["volume"] >= volume_spike * avg_volume
    return pd.DataFrame(
        {
            "return": ret,
            "sig_down": down.fillna(False),
            "sig_up": up.fillna(False),
            "wide_range": wide.fillna(False),
            "volume_spike": spike.fillna(False),
            "gap": gap,
            "realized_vol": vol,
        },
        index=ohlc.index,
    )


def _to_weekly(ohlc: pd.DataFrame) -> pd.DataFrame:
    agg = {
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume": "sum",
    }
    weekly = ohlc.resample("W-FRI").agg(agg).dropna(subset=["close"])
    last = ohlc.index.max()
    return weekly[weekly.index <= last]


def build_feature_frame(
    prices: dict,
    config: StrategyConfig | None = None,
) -> pd.DataFrame:
    """Build the model feature matrix on the configured timeframe."""
    config = config or StrategyConfig()
    config.validate()
    universe: UniverseConfig = config.universe

    under_ohlc = prices[universe.underlying].frame.copy()
    deriv_ohlc = prices[universe.derivative].frame.copy()
    if config.timeframe == "weekly":
        under_ohlc = _to_weekly(under_ohlc)
        deriv_ohlc = _to_weekly(deriv_ohlc)

    under = under_ohlc["close"].rename("underlying")
    deriv = deriv_ohlc["close"].rename("derivative")
    frame = pd.concat([under, deriv], axis=1).dropna()

    tandem_cols: list[str] = []
    for ticker in universe.tandem:
        if ticker not in prices:
            continue
        series = prices[ticker].close
        if config.timeframe == "weekly":
            series = series.resample("W-FRI").last()
        col = f"tandem_{ticker}"
        frame[col] = series
        tandem_cols.append(col)
    frame = frame.dropna(subset=["underlying", "derivative"])

    r_under = frame["underlying"].pct_change()
    r_deriv = frame["derivative"].pct_change()

    leverage = universe.derivative_leverage
    if config.timeframe == "weekly":
        # Weekly bars still need a daily-reset theoretical path. Approximate
        # with leverage * weekly return plus a convexity term from realized
        # daily variance when daily prices are available.
        gap = compounded_leverage_gap(
            prices[universe.derivative].close,
            prices[universe.underlying].close,
            leverage,
            window=max(config.gap_window * 5, 10),
        )
        gap = gap.resample("W-FRI").last().reindex(frame.index)
    else:
        gap = compounded_leverage_gap(
            frame["derivative"],
            frame["underlying"],
            leverage,
            window=config.gap_window,
        )
    frame["leverage_gap"] = gap

    log_y = np.log(frame["derivative"])
    log_x = pd.DataFrame({"log_under": np.log(frame["underlying"])}, index=frame.index)
    frame["log_residual"] = rolling_ols_residual(
        log_y,
        log_x,
        window=config.z_lookback,
        min_periods=config.min_periods,
    )

    frame["rel_potential"] = relative_potential(
        frame["derivative"],
        frame["underlying"],
        span=config.trend_span,
    )

    tandem_x = pd.DataFrame({"r_under": r_under}, index=frame.index)
    for col in tandem_cols:
        tandem_x[col] = frame[col].pct_change()
    tandem_x = tandem_x.dropna(how="all")
    tandem_resid = rolling_ols_residual(
        r_deriv.reindex(tandem_x.index),
        tandem_x,
        window=config.tandem_window,
        min_periods=max(10, config.tandem_window // 2),
    )
    frame["tandem_residual"] = tandem_resid.reindex(frame.index)

    lookback = config.z_lookback
    min_periods = config.min_periods
    frame["z_leverage_gap"] = _safe_zscore(frame["leverage_gap"], lookback, min_periods)
    frame["z_log_residual"] = _safe_zscore(frame["log_residual"], lookback, min_periods)
    frame["z_rel_potential"] = _safe_zscore(frame["rel_potential"], lookback, min_periods)
    frame["z_tandem"] = _safe_zscore(frame["tandem_residual"], lookback, min_periods)

    frame["score"] = (
        config.weight_leverage_gap * frame["z_leverage_gap"]
        + config.weight_log_residual * frame["z_log_residual"]
        + config.weight_rel_potential * frame["z_rel_potential"]
        + config.weight_tandem * frame["z_tandem"]
    )

    pa = significant_price_action(
        deriv_ohlc.reindex(frame.index),
        lookback=config.pa_vol_lookback,
        sigma=config.pa_sigma,
        volume_spike=config.volume_spike,
    )
    frame = frame.join(pa)
    frame["under_trend"] = _ema(frame["underlying"], config.trend_filter_span)
    frame["under_above_trend"] = frame["underlying"] >= frame["under_trend"]
    frame["r_underlying"] = r_under
    frame["r_derivative"] = r_deriv
    return frame
