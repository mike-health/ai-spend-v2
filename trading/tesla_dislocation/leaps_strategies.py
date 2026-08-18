"""Named long-dated call entry/exit algorithms.

Each strategy is a complete rule: when to buy an 18-month ~0.70-delta call
and when to sell it. One position at a time. Signals use data through the
close; the backtester fills the next open.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import pandas as pd


@dataclass(frozen=True)
class LeapsAlgo:
    name: str
    title: str
    thesis: str
    needs_derivative: bool
    take_pct: float
    stop_pct: float
    max_hold_bars: int
    entry: Callable[[pd.Series], bool]
    exit_extra: Callable[[pd.Series], bool] | None = None


def _b(value: object) -> bool:
    if pd.isna(value):
        return False
    return bool(value)


def _f(value: object, default: float = 0.0) -> float:
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default
    if pd.isna(number):
        return default
    return number


def _dislocation(row: pd.Series) -> bool:
    return (
        _f(row.get("score"), 0.0) <= -1.75
        and _b(row.get("sig_down"))
        and not _b(row.get("pre_earnings"))
    )


def _dislocation_exit(row: pd.Series) -> bool:
    return _f(row.get("score"), -9.0) >= 0.0


def _cheap_vol_dip(row: pd.Series) -> bool:
    return (
        _f(row.get("hv60_pct"), 1.0) <= 0.40
        and not _b(row.get("above_ema50"))
        and _b(row.get("above_ema200"))
        and _f(row.get("rsi14"), 50.0) <= 40.0
        and not _b(row.get("pre_earnings"))
    )


def _cheap_vol_exit(row: pd.Series) -> bool:
    return _b(row.get("above_ema50")) and _f(row.get("rsi14"), 0.0) >= 55.0


def _tandem_washout(row: pd.Series) -> bool:
    return (
        _f(row.get("z_tandem_5d"), 0.0) <= -1.50
        and _f(row.get("z_leverage_gap"), 0.0) <= 0.0
        and _b(row.get("above_ema200"))
        and not _b(row.get("pre_earnings"))
    )


def _tandem_exit(row: pd.Series) -> bool:
    return _f(row.get("z_tandem_5d"), -9.0) >= 0.25


def _oversold_uptrend(row: pd.Series) -> bool:
    return _f(row.get("rsi14"), 50.0) <= 30.0 and _b(row.get("above_ema200"))


def _oversold_exit(row: pd.Series) -> bool:
    return _f(row.get("rsi14"), 0.0) >= 55.0


def _post_earnings(row: pd.Series) -> bool:
    return (
        _b(row.get("post_earnings"))
        and _b(row.get("above_ema100"))
        and not _b(row.get("under_sig_down"))
    )


def _panic_reversal(row: pd.Series) -> bool:
    return (
        _b(row.get("panic_reversal"))
        and _f(row.get("score"), 0.0) <= 0.0
        and not _b(row.get("pre_earnings"))
    )


def _leverage_gap(row: pd.Series) -> bool:
    return _f(row.get("z_leverage_gap"), 0.0) <= -2.0 and not _b(row.get("pre_earnings"))


def _leverage_exit(row: pd.Series) -> bool:
    return _f(row.get("z_leverage_gap"), -9.0) >= 0.0


def _quality_washout(row: pd.Series) -> bool:
    washed = _f(row.get("score"), 0.0) <= -1.25 or _f(row.get("rsi14"), 50.0) <= 32.0
    return (
        washed
        and _f(row.get("hv60_pct"), 1.0) <= 0.70
        and _b(row.get("above_ema200"))
        and not _b(row.get("pre_earnings"))
    )


def _quality_exit(row: pd.Series) -> bool:
    return _f(row.get("score"), -9.0) >= 0.25 and _f(row.get("rsi14"), 0.0) >= 50.0


def _confirmed_gap(row: pd.Series) -> bool:
    return (
        _f(row.get("z_leverage_gap"), 0.0) <= -1.75
        and (_b(row.get("sig_down")) or _b(row.get("panic_reversal")))
        and not _b(row.get("pre_earnings"))
    )


def _delivery_cycle(row: pd.Series) -> bool:
    return _b(row.get("delivery_window")) and not _b(row.get("pre_earnings"))


def _opex_drift(row: pd.Series) -> bool:
    return _b(row.get("is_opex")) and not _b(row.get("pre_earnings"))


def _always_in(_row: pd.Series) -> bool:
    return True


ALGORITHMS: tuple[LeapsAlgo, ...] = (
    LeapsAlgo(
        name="dislocation_leaps",
        title="Derivative dislocation LEAPS",
        thesis=(
            "Buy 18-month calls when TSLL is unusually cheap versus Tesla, "
            "its trend, and the tandem basket, on a significant down bar, "
            "and not inside three days of earnings."
        ),
        needs_derivative=True,
        take_pct=0.80,
        stop_pct=0.40,
        max_hold_bars=60,
        entry=_dislocation,
        exit_extra=_dislocation_exit,
    ),
    LeapsAlgo(
        name="cheap_vol_trend_dip",
        title="Cheap-vol dip in the long trend",
        thesis=(
            "Buy when 60-day realized vol is in its lower 40th percentile, "
            "Tesla is below the 50-day but still above the 200-day, and RSI "
            "is at or under 40. Avoids paying up for panic vol."
        ),
        needs_derivative=False,
        take_pct=0.80,
        stop_pct=0.40,
        max_hold_bars=90,
        entry=_cheap_vol_dip,
        exit_extra=_cheap_vol_exit,
    ),
    LeapsAlgo(
        name="tandem_washout",
        title="Tandem-sector washout",
        thesis=(
            "Buy when QQQ/ARKK/RKLB have a 1.5σ five-day dump, TSLL is not "
            "rich versus Tesla, and the 200-day trend is intact. The stock "
            "was sold with the group, not on a Tesla-specific break."
        ),
        needs_derivative=True,
        take_pct=0.80,
        stop_pct=0.40,
        max_hold_bars=45,
        entry=_tandem_washout,
        exit_extra=_tandem_exit,
    ),
    LeapsAlgo(
        name="oversold_uptrend",
        title="RSI oversold in a 200-day uptrend",
        thesis=(
            "Classic long-term call timing: RSI(14) at or under 30 while "
            "Tesla is still above its 200-day average."
        ),
        needs_derivative=False,
        take_pct=0.80,
        stop_pct=0.40,
        max_hold_bars=90,
        entry=_oversold_uptrend,
        exit_extra=_oversold_exit,
    ),
    LeapsAlgo(
        name="post_earnings_hold",
        title="Post-earnings IV-crush hold",
        thesis=(
            "Buy one to five sessions after the after-close print if Tesla "
            "is still above the 100-day and did not print a significant "
            "down day. Captures the vol crush plus residual trend."
        ),
        needs_derivative=False,
        take_pct=0.80,
        stop_pct=0.40,
        max_hold_bars=40,
        entry=_post_earnings,
        exit_extra=None,
    ),
    LeapsAlgo(
        name="panic_reversal",
        title="Panic-volume failed breakdown",
        thesis=(
            "Yesterday was a significant down day on a volume spike; today "
            "holds above that low and the dislocation score is still "
            "negative. Wait one day so you are not catching the falling knife."
        ),
        needs_derivative=True,
        take_pct=0.80,
        stop_pct=0.40,
        max_hold_bars=40,
        entry=_panic_reversal,
        exit_extra=_dislocation_exit,
    ),
    LeapsAlgo(
        name="leverage_gap_only",
        title="2x path gap only",
        thesis=(
            "Buy when TSLL's 10-day path is at least 2σ cheap versus a "
            "perfect daily-reset 2× Tesla path. Ignores tandem and RSI."
        ),
        needs_derivative=True,
        take_pct=0.80,
        stop_pct=0.40,
        max_hold_bars=45,
        entry=_leverage_gap,
        exit_extra=_leverage_exit,
    ),
    LeapsAlgo(
        name="quality_washout",
        title="Quality washout (score or RSI, vol not rich)",
        thesis=(
            "Buy when either the dislocation score is ≤ −1.25 or RSI ≤ 32, "
            "60-day vol is not in the top 30% of the past year, and the "
            "200-day trend is intact. Hold about 20 sessions — the event "
            "study edge faded by 60 days."
        ),
        needs_derivative=True,
        take_pct=0.80,
        stop_pct=0.40,
        max_hold_bars=20,
        entry=_quality_washout,
        exit_extra=_quality_exit,
    ),
    LeapsAlgo(
        name="confirmed_gap",
        title="Confirmed 2x-gap (down bar or failed breakdown)",
        thesis=(
            "Buy when the TSLL 2× path gap is at least 1.75σ cheap and the "
            "same session is a significant down bar or a next-day failed "
            "breakdown. A tighter, confirmed version of the raw gap rule."
        ),
        needs_derivative=True,
        take_pct=0.80,
        stop_pct=0.40,
        max_hold_bars=15,
        entry=_confirmed_gap,
        exit_extra=_leverage_exit,
    ),
    LeapsAlgo(
        name="delivery_cycle",
        title="Delivery-window LEAPS",
        thesis=(
            "Buy in the first five sessions of January, April, July, or "
            "October — Tesla's usual delivery-print window — and hold about "
            "a quarter. Event study showed the 60-day Tesla/LEAPS drift "
            "after that window beat the average session."
        ),
        needs_derivative=False,
        take_pct=0.80,
        stop_pct=0.40,
        max_hold_bars=60,
        entry=_delivery_cycle,
        exit_extra=None,
    ),
    LeapsAlgo(
        name="opex_drift",
        title="Monthly options-expiry drift",
        thesis=(
            "Buy on monthly options expiration (third Friday) when it is "
            "not inside three days of earnings. Event study showed above-"
            "average 20- and 60-day modeled LEAPS returns after opex."
        ),
        needs_derivative=False,
        take_pct=0.80,
        stop_pct=0.40,
        max_hold_bars=40,
        entry=_opex_drift,
        exit_extra=None,
    ),
    LeapsAlgo(
        name="always_in_leaps",
        title="Always-in rolled LEAPS (baseline)",
        thesis=(
            "Always hold an 18-month 0.70-delta call and roll when tenor "
            "falls below nine months. No entry timing — the benchmark the "
            "other algorithms must beat."
        ),
        needs_derivative=False,
        take_pct=9.0,
        stop_pct=0.99,
        max_hold_bars=10_000,
        entry=_always_in,
        exit_extra=None,
    ),
)


def algorithm_by_name(name: str) -> LeapsAlgo:
    for algo in ALGORITHMS:
        if algo.name == name:
            return algo
    raise KeyError(name)
