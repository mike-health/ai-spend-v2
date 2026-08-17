"""Next-open LEAPS backtest with Black-Scholes marks."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .backtest import _max_drawdown, _metrics
from .leaps_strategies import ALGORITHMS, LeapsAlgo
from .options import LeapsSpec, model_premium, strike_for_delta


@dataclass
class LeapsTrade:
    entry_date: str
    exit_date: str
    spot_entry: float
    spot_exit: float
    strike: float
    premium_in: float
    premium_out: float
    bars: int
    net_return: float
    reason: str
    iv_in: float


@dataclass
class LeapsResult:
    name: str
    title: str
    thesis: str
    equity: pd.Series
    trades: list[LeapsTrade] = field(default_factory=list)
    metrics: dict[str, float] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)


def _open_spot(features: pd.DataFrame, prices: dict, underlying: str, i: int) -> float:
    ts = features.index[i]
    frame = prices[underlying].frame
    if ts in frame.index and np.isfinite(frame.loc[ts, "open"]):
        return float(frame.loc[ts, "open"])
    return float(features["underlying"].iloc[i])


def run_leaps_algo(
    features: pd.DataFrame,
    prices: dict,
    algo: LeapsAlgo,
    spec: LeapsSpec | None = None,
    starting_equity: float = 10_000.0,
    underlying: str = "TSLA",
) -> LeapsResult:
    spec = spec or LeapsSpec()
    fee = spec.fee_bps / 10_000.0
    idx = features.index
    equity = np.full(len(idx), starting_equity, dtype=float)
    cash = starting_equity
    contracts = 0.0
    strike = float("nan")
    tenor = spec.tenor_years
    entry_i = -1
    entry_px = float("nan")
    entry_spot = float("nan")
    entry_iv = float("nan")
    pending: str | None = None
    exit_reason = ""
    trades: list[LeapsTrade] = []
    in_pos = False

    def mark(i: int, use_open: bool) -> float:
        spot = _open_spot(features, prices, underlying, i) if use_open else float(features["underlying"].iloc[i])
        sigma = float(features["iv_proxy"].iloc[i])
        remaining = max(tenor - (i - entry_i) / 365.25, 1e-4) if entry_i >= 0 else spec.tenor_years
        return model_premium(spot, strike, remaining, sigma, spec)

    for i, _ts in enumerate(idx):
        if pending == "enter" and not in_pos:
            spot = _open_spot(features, prices, underlying, i)
            sigma = float(features["iv_proxy"].iloc[i])
            if np.isfinite(spot) and np.isfinite(sigma) and spot > 0:
                strike = strike_for_delta(spot, spec.tenor_years, spec.rate, sigma, spec.target_delta)
                tenor = spec.tenor_years
                premium = model_premium(spot, strike, tenor, sigma, spec)
                if premium > 0 and cash > 0:
                    spend = cash * (1.0 - fee)
                    contracts = spend / premium
                    cash = 0.0
                    in_pos = True
                    entry_i = i
                    entry_px = premium
                    entry_spot = spot
                    entry_iv = sigma
            pending = None
        elif pending == "exit" and in_pos:
            spot = _open_spot(features, prices, underlying, i)
            premium = mark(i, use_open=True)
            proceeds = contracts * premium * (1.0 - fee)
            gross = premium / entry_px - 1.0 if entry_px else 0.0
            trades.append(
                LeapsTrade(
                    entry_date=str(idx[entry_i].date()),
                    exit_date=str(idx[i].date()),
                    spot_entry=entry_spot,
                    spot_exit=spot,
                    strike=strike,
                    premium_in=entry_px,
                    premium_out=premium,
                    bars=i - entry_i,
                    net_return=(1.0 + gross) * (1.0 - fee) * (1.0 - fee) - 1.0,
                    reason=exit_reason,
                    iv_in=entry_iv,
                )
            )
            cash = proceeds
            contracts = 0.0
            in_pos = False
            entry_i = -1
            pending = None
            if algo.name == "always_in_leaps" and i < len(idx) - 1:
                pending = "enter"

        if in_pos:
            equity[i] = contracts * mark(i, use_open=False)
        else:
            equity[i] = cash

        row = features.iloc[i]
        if not in_pos and pending is None and algo.entry(row):
            pending = "enter"
            exit_reason = "entry"
        elif in_pos and pending is None:
            held = i - entry_i
            marked_px = mark(i, use_open=False)
            ret = marked_px / entry_px - 1.0 if entry_px else 0.0
            remaining = tenor - held / 365.25
            exit_reason = ""
            if ret <= -algo.stop_pct:
                pending, exit_reason = "exit", f"stop {ret:.1%}"
            elif ret >= algo.take_pct:
                pending, exit_reason = "exit", f"take-profit {ret:.1%}"
            elif held >= algo.max_hold_bars:
                pending, exit_reason = "exit", f"time-stop {held} bars"
            elif remaining <= spec.roll_tenor_years and algo.name == "always_in_leaps":
                pending, exit_reason = "exit", "roll"
            elif algo.exit_extra is not None and algo.exit_extra(row):
                pending, exit_reason = "exit", "rule exit"

    if in_pos:
        i = len(idx) - 1
        premium = mark(i, use_open=False)
        cash = contracts * premium * (1.0 - fee)
        trades.append(
            LeapsTrade(
                entry_date=str(idx[entry_i].date()),
                exit_date=str(idx[i].date()),
                spot_entry=entry_spot,
                spot_exit=float(features["underlying"].iloc[i]),
                strike=strike,
                premium_in=entry_px,
                premium_out=premium,
                bars=i - entry_i,
                net_return=premium / entry_px - 1.0 if entry_px else 0.0,
                reason="end of sample",
                iv_in=entry_iv,
            )
        )
        equity[i] = cash

    eq = pd.Series(equity, index=idx, name=algo.name)
    metrics = _metrics(eq, [], "daily")
    wins = [t for t in trades if t.net_return > 0]
    losses = [t for t in trades if t.net_return <= 0]
    metrics["trade_count"] = float(len(trades))
    metrics["win_rate"] = float(len(wins) / len(trades)) if trades else 0.0
    metrics["avg_win"] = float(np.mean([t.net_return for t in wins])) if wins else 0.0
    metrics["avg_loss"] = float(np.mean([t.net_return for t in losses])) if losses else 0.0
    metrics["profit_factor"] = (
        float(sum(t.net_return for t in wins) / abs(sum(t.net_return for t in losses)))
        if losses and sum(t.net_return for t in losses) != 0
        else float("inf") if wins else 0.0
    )
    metrics["avg_hold_bars"] = float(np.mean([t.bars for t in trades])) if trades else 0.0
    metrics["calmar"] = (
        float(metrics["cagr"] / abs(metrics["max_drawdown"]))
        if metrics.get("max_drawdown")
        else float("nan")
    )
    return LeapsResult(
        name=algo.name,
        title=algo.title,
        thesis=algo.thesis,
        equity=eq,
        trades=trades,
        metrics=metrics,
        notes=[
            "18-month ~0.70-delta calls marked with Black-Scholes and a realized-vol IV proxy.",
            "Fills at next open. Options fee 50 bps per leg. Not a live options tape.",
            "One position at a time; 100% of the sleeve is in the call when in a trade.",
        ],
    )


def run_all_leaps(
    features: pd.DataFrame,
    prices: dict,
    spec: LeapsSpec | None = None,
    starting_equity: float = 10_000.0,
    underlying: str = "TSLA",
) -> list[LeapsResult]:
    results = []
    for algo in ALGORITHMS:
        results.append(
            run_leaps_algo(
                features,
                prices,
                algo,
                spec=spec,
                starting_equity=starting_equity,
                underlying=underlying,
            )
        )
    return results
