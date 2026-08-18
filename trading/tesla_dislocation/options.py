"""Black-Scholes marks for research LEAPS. Not a live options tape.

Premium each day is a model price from the spot, remaining tenor, and a
realized-vol IV proxy. Live fills, spreads, and the real IV surface will
differ — treat P&L as a ranking tool, not a broker statement.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import erf, exp, log, sqrt

import numpy as np
import pandas as pd


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + erf(x / sqrt(2.0)))


def bs_call(spot: float, strike: float, tenor_years: float, rate: float, sigma: float) -> float:
    if spot <= 0 or strike <= 0 or sigma <= 0:
        return max(spot - strike, 0.0)
    if tenor_years <= 1e-6:
        return max(spot - strike, 0.0)
    vol_sqrt_t = sigma * sqrt(tenor_years)
    d1 = (log(spot / strike) + (rate + 0.5 * sigma * sigma) * tenor_years) / vol_sqrt_t
    d2 = d1 - vol_sqrt_t
    return spot * _norm_cdf(d1) - strike * exp(-rate * tenor_years) * _norm_cdf(d2)


def bs_call_delta(spot: float, strike: float, tenor_years: float, rate: float, sigma: float) -> float:
    if spot <= 0 or strike <= 0 or sigma <= 0 or tenor_years <= 1e-6:
        return 1.0 if spot > strike else 0.0
    vol_sqrt_t = sigma * sqrt(tenor_years)
    d1 = (log(spot / strike) + (rate + 0.5 * sigma * sigma) * tenor_years) / vol_sqrt_t
    return _norm_cdf(d1)


def strike_for_delta(
    spot: float,
    tenor_years: float,
    rate: float,
    sigma: float,
    target_delta: float = 0.65,
) -> float:
    """Solve for the call strike whose BS delta is nearest target_delta."""
    low, high = spot * 0.35, spot * 1.45
    for _ in range(40):
        mid = 0.5 * (low + high)
        delta = bs_call_delta(spot, mid, tenor_years, rate, sigma)
        if delta > target_delta:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


def realized_vol(close: pd.Series, window: int = 60) -> pd.Series:
    return close.pct_change().rolling(window, min_periods=max(10, window // 2)).std(ddof=1) * np.sqrt(252.0)


def parkinson_vol(high: pd.Series, low: pd.Series, window: int = 20) -> pd.Series:
    log_hl = np.log(high / low.replace(0, np.nan))
    variance = (log_hl ** 2).rolling(window, min_periods=max(8, window // 2)).mean() / (4.0 * np.log(2.0))
    return np.sqrt(variance) * np.sqrt(252.0)


def iv_proxy(close: pd.Series, high: pd.Series | None = None, low: pd.Series | None = None) -> pd.Series:
    """Blend of 20d/60d close-to-close HV and Parkinson range vol.

    A 10% vol premium is applied so the model is not structurally cheap
    versus a real bid. Clipped to a Tesla-like 25%–150% band.
    """
    hv20 = realized_vol(close, 20)
    hv60 = realized_vol(close, 60)
    blended = 0.35 * hv20 + 0.65 * hv60
    if high is not None and low is not None:
        park = parkinson_vol(high, low, 20)
        blended = 0.75 * blended + 0.25 * park
    premium = blended * 1.10
    return premium.clip(lower=0.25, upper=1.50).rename("iv_proxy")


@dataclass(frozen=True)
class LeapsSpec:
    tenor_years: float = 1.5
    target_delta: float = 0.70
    rate: float = 0.045
    fee_bps: float = 50.0
    roll_tenor_years: float = 0.75


def model_premium(spot: float, strike: float, tenor_years: float, sigma: float, spec: LeapsSpec | None = None) -> float:
    spec = spec or LeapsSpec()
    return bs_call(spot, strike, tenor_years, spec.rate, sigma)
