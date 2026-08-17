"""Aggressive short-hold ways to harvest Tesla / TSLL washouts.

Same entry idea as the LEAPS study (derivative cheap versus Tesla), but the
vehicle is either TSLL or a short-dated call so gamma is larger and holds
are days, not months. 100% of the sleeve is in the trade — that is the
max-profit ranking, not a recommended live size.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal

import pandas as pd

from .backtest import _metrics
from .data import load_universe, snapshot_meta
from .discover import COMMON_START, _result_payload, _slice
from .leaps_backtest import LeapsResult, LeapsTrade, run_leaps_algo
from .leaps_features import build_leaps_features
from .leaps_strategies import (
    LeapsAlgo,
    _b,
    _dislocation,
    _dislocation_exit,
    _f,
    _leverage_exit,
    _leverage_gap,
    _quality_washout,
)
from .options import LeapsSpec
from .report import write_json


def _gap_15(row: pd.Series) -> bool:
    return _f(row.get("z_leverage_gap"), 0.0) <= -1.50 and not _b(row.get("pre_earnings"))


Vehicle = Literal["tsll", "call"]


@dataclass(frozen=True)
class AggressiveAlgo:
    name: str
    title: str
    thesis: str
    vehicle: Vehicle
    entry: Callable[[pd.Series], bool]
    exit_extra: Callable[[pd.Series], bool] | None
    take_pct: float
    stop_pct: float
    max_hold_bars: int
    tenor_days: int = 21
    target_delta: float = 0.50
    fee_bps: float = 100.0
    tsll_entry_z: float = -1.50
    tsll_require_pa: bool = False


AGGRESSIVE: tuple[AggressiveAlgo, ...] = (
    AggressiveAlgo(
        name="tsll_gap2_5d",
        title="TSLL 5-day sprint on 2σ gap",
        thesis="Buy TSLL when the 2× path is 2σ cheap; dump it within 5 sessions or +20%.",
        vehicle="tsll",
        entry=_leverage_gap,
        exit_extra=_leverage_exit,
        take_pct=0.20,
        stop_pct=0.10,
        max_hold_bars=5,
        tsll_entry_z=-2.0,
        tsll_require_pa=False,
        fee_bps=10.0,
    ),
    AggressiveAlgo(
        name="tsll_gap15_5d",
        title="TSLL 5-day sprint on 1.5σ gap",
        thesis="Same sprint, easier trigger (−1.5σ) for more swings.",
        vehicle="tsll",
        entry=_gap_15,
        exit_extra=_leverage_exit,
        take_pct=0.20,
        stop_pct=0.10,
        max_hold_bars=5,
        tsll_entry_z=-1.5,
        tsll_require_pa=False,
        fee_bps=10.0,
    ),
    AggressiveAlgo(
        name="tsll_disloc_5d",
        title="TSLL 5-day sprint on full dislocation",
        thesis="TSLL only when the full score is ≤ −1.75 with a down bar; 5-day cap.",
        vehicle="tsll",
        entry=_dislocation,
        exit_extra=_dislocation_exit,
        take_pct=0.25,
        stop_pct=0.12,
        max_hold_bars=5,
        tsll_entry_z=-1.75,
        tsll_require_pa=True,
        fee_bps=10.0,
    ),
    AggressiveAlgo(
        name="call21_atm_gap2_5d",
        title="21-day 50-delta call, 5-day hold, 2σ gap",
        thesis="ATM-ish weekly/monthly call on the 2σ TSLL gap; exit in 5 days or +100%.",
        vehicle="call",
        entry=_leverage_gap,
        exit_extra=_leverage_exit,
        take_pct=1.00,
        stop_pct=0.50,
        max_hold_bars=5,
        tenor_days=21,
        target_delta=0.50,
        fee_bps=100.0,
    ),
    AggressiveAlgo(
        name="call21_otm_gap2_5d",
        title="21-day 35-delta call, 5-day hold, 2σ gap",
        thesis="OTM call for more torque on the same 2σ gap. Most of these expire worthless if Tesla only grinds.",
        vehicle="call",
        entry=_leverage_gap,
        exit_extra=_leverage_exit,
        take_pct=1.50,
        stop_pct=0.60,
        max_hold_bars=5,
        tenor_days=21,
        target_delta=0.35,
        fee_bps=100.0,
    ),
    AggressiveAlgo(
        name="call7_otm_gap2_3d",
        title="7-day 40-delta call, 3-day hold, 2σ gap",
        thesis="Near-weekly call. Highest gamma, highest theta. Out in 3 sessions or +200%.",
        vehicle="call",
        entry=_leverage_gap,
        exit_extra=_leverage_exit,
        take_pct=2.00,
        stop_pct=0.60,
        max_hold_bars=3,
        tenor_days=7,
        target_delta=0.40,
        fee_bps=150.0,
    ),
    AggressiveAlgo(
        name="call21_atm_disloc_8d",
        title="21-day 50-delta call on full dislocation",
        thesis="Short-dated ATM call only on the rare full dislocation; hold up to 8 days.",
        vehicle="call",
        entry=_dislocation,
        exit_extra=_dislocation_exit,
        take_pct=1.00,
        stop_pct=0.50,
        max_hold_bars=8,
        tenor_days=21,
        target_delta=0.50,
        fee_bps=100.0,
    ),
    AggressiveAlgo(
        name="call7_otm_disloc_5d",
        title="7-day 40-delta call on full dislocation",
        thesis="Weekly OTM call on the high-quality washout only.",
        vehicle="call",
        entry=_dislocation,
        exit_extra=_dislocation_exit,
        take_pct=2.00,
        stop_pct=0.60,
        max_hold_bars=5,
        tenor_days=7,
        target_delta=0.40,
        fee_bps=150.0,
    ),
    AggressiveAlgo(
        name="call45_atm_gap15_8d",
        title="45-day 50-delta call on 1.5σ gap",
        thesis="A bit more tenor so theta is slower; still a short hold (8 days).",
        vehicle="call",
        entry=_gap_15,
        exit_extra=_leverage_exit,
        take_pct=0.80,
        stop_pct=0.45,
        max_hold_bars=8,
        tenor_days=45,
        target_delta=0.50,
        fee_bps=75.0,
    ),
    AggressiveAlgo(
        name="call21_atm_quality_5d",
        title="21-day 50-delta call on quality washout",
        thesis="ATM monthly on score/RSI washout with vol not rich; 5-day cap.",
        vehicle="call",
        entry=_quality_washout,
        exit_extra=None,
        take_pct=1.00,
        stop_pct=0.50,
        max_hold_bars=5,
        tenor_days=21,
        target_delta=0.50,
        fee_bps=100.0,
    ),
    AggressiveAlgo(
        name="call21_atm_gap15_3d",
        title="21-day 50-delta call, 3-day snap, 1.5σ gap",
        thesis="More signals, faster exit. Designed to grab the 3–5 day bounce the event study found.",
        vehicle="call",
        entry=_gap_15,
        exit_extra=_leverage_exit,
        take_pct=0.80,
        stop_pct=0.45,
        max_hold_bars=3,
        tenor_days=21,
        target_delta=0.50,
        fee_bps=100.0,
    ),
)


def _run_tsll(prices: dict, features: pd.DataFrame, algo: AggressiveAlgo) -> LeapsResult:
    """Next-open TSLL tactical book using the aggressive entry/exit callables."""
    deriv = prices["TSLL"].frame.reindex(features.index)
    fee = algo.fee_bps / 10_000.0
    idx = features.index
    equity = [10_000.0] * len(idx)
    cash = 10_000.0
    shares = 0.0
    in_pos = False
    pending: str | None = None
    exit_reason = ""
    entry_i = -1
    entry_px = float("nan")
    trades: list[LeapsTrade] = []

    def px_open(i: int) -> float:
        value = deriv["open"].iloc[i]
        if pd.notna(value) and float(value) > 0:
            return float(value)
        return float(deriv["close"].iloc[i])

    def px_close(i: int) -> float:
        return float(deriv["close"].iloc[i])

    for i in range(len(idx)):
        if pending == "enter" and not in_pos:
            price = px_open(i)
            if price > 0 and cash > 0:
                spend = cash * (1.0 - fee)
                shares = spend / price
                cash = 0.0
                in_pos = True
                entry_i = i
                entry_px = price
            pending = None
        elif pending == "exit" and in_pos:
            price = px_open(i)
            proceeds = shares * price * (1.0 - fee)
            gross = price / entry_px - 1.0 if entry_px else 0.0
            trades.append(
                LeapsTrade(
                    entry_date=str(idx[entry_i].date()),
                    exit_date=str(idx[i].date()),
                    spot_entry=entry_px,
                    spot_exit=price,
                    strike=float("nan"),
                    premium_in=entry_px,
                    premium_out=price,
                    bars=i - entry_i,
                    net_return=(1.0 + gross) * (1.0 - fee) * (1.0 - fee) - 1.0,
                    reason=exit_reason,
                    iv_in=float("nan"),
                )
            )
            cash = proceeds
            shares = 0.0
            in_pos = False
            entry_i = -1
            pending = None

        equity[i] = shares * px_close(i) if in_pos else cash
        row = features.iloc[i]
        if not in_pos and pending is None and algo.entry(row):
            pending = "enter"
        elif in_pos and pending is None:
            held = i - entry_i
            ret = px_close(i) / entry_px - 1.0 if entry_px else 0.0
            if ret <= -algo.stop_pct:
                pending, exit_reason = "exit", f"stop {ret:.1%}"
            elif ret >= algo.take_pct:
                pending, exit_reason = "exit", f"take-profit {ret:.1%}"
            elif held >= algo.max_hold_bars:
                pending, exit_reason = "exit", f"time-stop {held} bars"
            elif algo.exit_extra is not None and algo.exit_extra(row):
                pending, exit_reason = "exit", "rule exit"

    if in_pos:
        i = len(idx) - 1
        price = px_close(i)
        cash = shares * price * (1.0 - fee)
        trades.append(
            LeapsTrade(
                entry_date=str(idx[entry_i].date()),
                exit_date=str(idx[i].date()),
                spot_entry=entry_px,
                spot_exit=price,
                strike=float("nan"),
                premium_in=entry_px,
                premium_out=price,
                bars=i - entry_i,
                net_return=price / entry_px - 1.0 if entry_px else 0.0,
                reason="end of sample",
                iv_in=float("nan"),
            )
        )
        equity[i] = cash

    eq = pd.Series(equity, index=idx, name=algo.name)
    metrics = _metrics(eq, [], "daily")
    wins = [t for t in trades if t.net_return > 0]
    losses = [t for t in trades if t.net_return <= 0]
    metrics["trade_count"] = float(len(trades))
    metrics["win_rate"] = float(len(wins) / len(trades)) if trades else 0.0
    metrics["avg_win"] = float(sum(t.net_return for t in wins) / len(wins)) if wins else 0.0
    metrics["avg_loss"] = float(sum(t.net_return for t in losses) / len(losses)) if losses else 0.0
    metrics["profit_factor"] = (
        float(sum(t.net_return for t in wins) / abs(sum(t.net_return for t in losses)))
        if losses and sum(t.net_return for t in losses) != 0
        else float("inf") if wins else 0.0
    )
    metrics["avg_hold_bars"] = float(sum(t.bars for t in trades) / len(trades)) if trades else 0.0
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
            "Vehicle: TSLL (2x daily Tesla ETF). Next-open fills.",
            f"Take {algo.take_pct:.0%} / stop {algo.stop_pct:.0%} / max hold {algo.max_hold_bars} sessions.",
            f"Fee {algo.fee_bps:.0f} bps per leg. 100% of the sleeve when in a trade.",
        ],
    )


def _run_call(prices: dict, features: pd.DataFrame, algo: AggressiveAlgo) -> LeapsResult:
    spec = LeapsSpec(
        tenor_years=algo.tenor_days / 365.25,
        target_delta=algo.target_delta,
        fee_bps=algo.fee_bps,
        roll_tenor_years=0.0,
    )
    leaps_algo = LeapsAlgo(
        name=algo.name,
        title=algo.title,
        thesis=algo.thesis,
        needs_derivative=True,
        take_pct=algo.take_pct,
        stop_pct=algo.stop_pct,
        max_hold_bars=algo.max_hold_bars,
        entry=algo.entry,
        exit_extra=algo.exit_extra,
    )
    result = run_leaps_algo(features, prices, leaps_algo, spec=spec)
    result.notes = [
        f"Vehicle: {algo.tenor_days}-day ~{algo.target_delta:.2f}-delta Tesla call (Black-Scholes mark).",
        f"Take {algo.take_pct:.0%} / stop {algo.stop_pct:.0%} / max hold {algo.max_hold_bars} sessions.",
        f"Fee {algo.fee_bps:.0f} bps per leg (weeklies are wide). Not a live options tape.",
        "100% of the sleeve when in a trade — live size should be a fraction of that.",
    ]
    return result


def run_aggressive(prices: dict, features: pd.DataFrame) -> list[LeapsResult]:
    results = []
    for algo in AGGRESSIVE:
        if algo.vehicle == "tsll":
            results.append(_run_tsll(prices, features, algo))
        else:
            results.append(_run_call(prices, features, algo))
    results.sort(key=lambda r: r.metrics.get("total_return", float("-inf")), reverse=True)
    return results


def sleeve_return(result: LeapsResult, allocation: float = 0.25) -> float:
    """Compound trade net returns using only `allocation` of equity each time."""
    equity = 1.0
    for trade in result.trades:
        equity *= 1.0 + allocation * trade.net_return
    return equity - 1.0


def format_aggressive(results: list[LeapsResult]) -> str:
    lines = [
        "# Aggressive short-hold ranking",
        "",
        "Same washout entries, faster vehicles. Window 2022-08-09 → last snapshot.",
        "100% of the sleeve is in the trade so totals are *max-profit*, not a live size.",
        "Short-dated calls use a Black-Scholes / realized-vol mark and a fat options fee.",
        "",
        "| Rank | Algorithm | Vehicle | All-in | 25% sleeve | Max DD | Trades | Win | Hold | PF |",
        "|---:|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for i, result in enumerate(results, start=1):
        m = result.metrics
        vehicle = "TSLL" if result.name.startswith("tsll") else "call"
        lines.append(
            f"| {i} | {result.title} | {vehicle} | {m.get('total_return', float('nan')):.1%} | "
            f"{sleeve_return(result, 0.25):.1%} | {m.get('max_drawdown', float('nan')):.1%} | "
            f"{int(m.get('trade_count', 0))} | {m.get('win_rate', 0):.0%} | "
            f"{m.get('avg_hold_bars', 0):.1f} | {m.get('profit_factor', 0):.2f} |"
        )
    winners = [r for r in results if r.metrics.get("total_return", 0) > 0][:3]
    lines += ["", "## Three most aggressive books that still made money", ""]
    for i, result in enumerate(winners, start=1):
        m = result.metrics
        lines += [
            f"### {i}. {result.title} (`{result.name}`)",
            "",
            result.thesis,
            "",
            f"Return **{m.get('total_return', float('nan')):.1%}**, max DD {m.get('max_drawdown', float('nan')):.1%}, "
            f"{int(m.get('trade_count', 0))} trades, win {m.get('win_rate', 0):.0%}, "
            f"avg hold {m.get('avg_hold_bars', 0):.1f} sessions.",
            "",
            *[f"- {n}" for n in result.notes],
            "",
            "| Entry | Exit | In → out | Net | Why |",
            "|---|---|---|---:|---|",
        ]
        for trade in result.trades:
            lines.append(
                f"| {trade.entry_date} | {trade.exit_date} | "
                f"{trade.premium_in:.2f} → {trade.premium_out:.2f} | "
                f"{trade.net_return:.1%} | {trade.reason} |"
            )
        lines.append("")
    return "\n".join(lines)


def discover_aggressive(refresh: bool = False, out_dir: Path | None = None) -> dict:
    prices = load_universe(refresh=refresh)
    features = _slice(build_leaps_features(prices), COMMON_START)
    results = run_aggressive(prices, features)
    text = format_aggressive(results)
    payload = {
        "window_start": COMMON_START,
        "data": snapshot_meta(prices),
        "algorithms": [_result_payload(r) for r in results],
        "top3": [r.name for r in results if r.metrics.get("total_return", 0) > 0][:3],
    }
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "aggressive_ranking.md").write_text(text + "\n")
        write_json(out_dir / "aggressive_ranking.json", payload)
    return {"text": text, "payload": payload, "results": results}
