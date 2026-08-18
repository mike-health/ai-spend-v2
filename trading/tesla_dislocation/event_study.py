"""Forward-return review of historical Tesla setups.

This is the price-action study the algorithms are built from: for each
setup type, measure subsequent Tesla and modeled-LEAPS returns. Overlapping
events are allowed — this is an event study, not a no-overlap backtest.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .leaps_strategies import _b, _f
from .options import LeapsSpec, model_premium, strike_for_delta


HORIZONS = (5, 20, 60, 126)


@dataclass
class SetupStat:
    name: str
    n: int
    horizons: dict[int, dict[str, float]]


def _forward_returns(close: pd.Series, horizons: tuple[int, ...] = HORIZONS) -> pd.DataFrame:
    out = pd.DataFrame(index=close.index)
    for horizon in horizons:
        out[f"fwd_{horizon}"] = close.shift(-horizon) / close - 1.0
    return out


def _leaps_forward(features: pd.DataFrame, spec: LeapsSpec, horizon: int) -> pd.Series:
    spots = features["underlying"].to_numpy(dtype=float)
    ivs = features["iv_proxy"].to_numpy(dtype=float)
    values = np.full(len(features), np.nan)
    for i in range(len(features) - horizon):
        spot = spots[i]
        sigma = ivs[i]
        if not np.isfinite(spot) or not np.isfinite(sigma) or spot <= 0:
            continue
        strike = strike_for_delta(spot, spec.tenor_years, spec.rate, sigma, spec.target_delta)
        entry = model_premium(spot, strike, spec.tenor_years, sigma, spec)
        later = i + horizon
        exit_px = model_premium(
            spots[later],
            strike,
            max(spec.tenor_years - horizon / 365.25, 1e-4),
            ivs[later],
            spec,
        )
        if entry > 0 and np.isfinite(exit_px):
            values[i] = exit_px / entry - 1.0
    return pd.Series(values, index=features.index)


def _summarize(mask: pd.Series, fwd: pd.DataFrame, leaps_fwd: dict[int, pd.Series]) -> dict[int, dict[str, float]]:
    rows: dict[int, dict[str, float]] = {}
    for horizon in HORIZONS:
        sample = fwd.loc[mask, f"fwd_{horizon}"].dropna()
        leaps = leaps_fwd[horizon].loc[mask].dropna()
        rows[horizon] = {
            "n": float(len(sample)),
            "tsla_mean": float(sample.mean()) if len(sample) else float("nan"),
            "tsla_median": float(sample.median()) if len(sample) else float("nan"),
            "tsla_hit": float((sample > 0).mean()) if len(sample) else float("nan"),
            "leaps_mean": float(leaps.mean()) if len(leaps) else float("nan"),
            "leaps_hit": float((leaps > 0).mean()) if len(leaps) else float("nan"),
        }
    return rows


def run_event_study(features: pd.DataFrame, spec: LeapsSpec | None = None) -> list[SetupStat]:
    spec = spec or LeapsSpec()
    fwd = _forward_returns(features["underlying"])
    leaps_fwd = {h: _leaps_forward(features, spec, h) for h in HORIZONS}

    setups: dict[str, pd.Series] = {
        "all_sessions": pd.Series(True, index=features.index),
        "tsla_sig_down": features["under_sig_down"].astype(bool),
        "tsll_sig_down": features["sig_down"].astype(bool),
        "dislocation_entry": features.apply(
            lambda r: _f(r.get("score"), 0) <= -1.75 and _b(r.get("sig_down")),
            axis=1,
        ),
        "leverage_gap_2s": features["z_leverage_gap"] <= -2.0,
        "rsi_oversold_uptrend": (features["rsi14"] <= 30) & features["above_ema200"].astype(bool),
        "cheap_vol_dip": (
            (features["hv60_pct"] <= 0.40)
            & ~features["above_ema50"].astype(bool)
            & features["above_ema200"].astype(bool)
            & (features["rsi14"] <= 40)
        ),
        "tandem_5d_dump": features["z_tandem_5d"] <= -1.50,
        "panic_reversal": features["panic_reversal"].astype(bool),
        "post_earnings_1_5d": features["post_earnings"].astype(bool),
        "pre_earnings_3d": features["pre_earnings"].astype(bool),
        "delivery_window": features["delivery_window"].astype(bool),
        "opex": features["is_opex"].astype(bool),
        "quality_washout": (
            ((features["score"] <= -1.25) | (features["rsi14"] <= 32))
            & (features["hv60_pct"] <= 0.70)
            & features["above_ema200"].astype(bool)
        ),
    }

    stats = []
    for name, mask in setups.items():
        aligned = mask.reindex(features.index).fillna(False).astype(bool)
        stats.append(SetupStat(name=name, n=int(aligned.sum()), horizons=_summarize(aligned, fwd, leaps_fwd)))
    return stats


def format_event_study(stats: list[SetupStat]) -> str:
    lines = [
        "# Tesla setup event study",
        "",
        "Forward returns after the close of each setup session. Overlapping",
        "events are kept. LEAPS column is a modeled 18-month 0.70-delta call.",
        "",
        "| Setup | n | 5d TSLA | 20d TSLA | 60d TSLA | 20d hit | 20d LEAPS | 60d LEAPS |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for stat in stats:
        h5 = stat.horizons[5]
        h20 = stat.horizons[20]
        h60 = stat.horizons[60]
        lines.append(
            f"| {stat.name} | {stat.n} | "
            f"{h5['tsla_mean']:.1%} | {h20['tsla_mean']:.1%} | {h60['tsla_mean']:.1%} | "
            f"{h20['tsla_hit']:.0%} | {h20['leaps_mean']:.1%} | {h60['leaps_mean']:.1%} |"
        )
    return "\n".join(lines)
