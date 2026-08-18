"""Run the event study and rank LEAPS entry algorithms."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .data import load_universe, snapshot_meta
from .event_study import format_event_study, run_event_study
from .leaps_backtest import LeapsResult, run_all_leaps
from .leaps_features import build_leaps_features
from .options import LeapsSpec
from .report import write_json


COMMON_START = "2022-08-09"


def _slice(features: pd.DataFrame, start: str | None) -> pd.DataFrame:
    if not start:
        return features
    return features.loc[features.index >= pd.Timestamp(start)].copy()


def rank_entry_algorithms(results: list[LeapsResult], min_trades: int = 1) -> list[LeapsResult]:
    """Most profitable timed rules: positive return, then total return, then trade count."""
    timed = [r for r in results if r.name != "always_in_leaps"]
    timed.sort(
        key=lambda r: (
            r.metrics.get("total_return", 0) > 0,
            r.metrics.get("total_return", float("-inf")),
            r.metrics.get("trade_count", 0),
            r.metrics.get("calmar", float("-inf")),
        ),
        reverse=True,
    )
    return timed


def _result_payload(result: LeapsResult) -> dict:
    return {
        "name": result.name,
        "title": result.title,
        "thesis": result.thesis,
        "metrics": {k: (None if pd.isna(v) else v) for k, v in result.metrics.items()},
        "notes": result.notes,
        "trades": [
            {
                "entry_date": t.entry_date,
                "exit_date": t.exit_date,
                "spot_entry": round(t.spot_entry, 2),
                "spot_exit": round(t.spot_exit, 2),
                "strike": round(t.strike, 2),
                "premium_in": round(t.premium_in, 2),
                "premium_out": round(t.premium_out, 2),
                "bars": t.bars,
                "net_return": round(t.net_return, 4),
                "reason": t.reason,
                "iv_in": round(t.iv_in, 3),
            }
            for t in result.trades
        ],
    }


def format_ranking(results: list[LeapsResult], baseline: LeapsResult | None, top: list[LeapsResult]) -> str:
    lines = [
        "# LEAPS entry algorithms — ranking",
        "",
        "Window starts 2022-08-09 (TSLL listing) through the last snapshot session.",
        "Each algorithm buys an 18-month ~0.70-delta Tesla call, one position at a",
        "time, marked with Black-Scholes and a realized-vol IV proxy. **This is not",
        "a live options tape.** Spreads, early assignment, and the real IV surface",
        "are not modeled. Rank by total sleeve return. The always-in rolled",
        "LEAPS book is the benchmark, not a timed entry rule.",
        "",
        "| Rank | Algorithm | Return | CAGR | Max DD | Sharpe | Calmar | Trades | Win | PF |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for i, result in enumerate(results, start=1):
        m = result.metrics
        mark = " *(baseline)*" if result.name == "always_in_leaps" else ""
        lines.append(
            f"| {i} | {result.title}{mark} | {m.get('total_return', float('nan')):.1%} | "
            f"{m.get('cagr', float('nan')):.1%} | {m.get('max_drawdown', float('nan')):.1%} | "
            f"{m.get('sharpe', float('nan')):.2f} | {m.get('calmar', float('nan')):.2f} | "
            f"{int(m.get('trade_count', 0))} | {m.get('win_rate', 0):.0%} | "
            f"{m.get('profit_factor', 0):.2f} |"
        )
    lines += ["", "## Three timed entry algorithms to keep", ""]
    if baseline:
        bm = baseline.metrics
        lines.append(
            f"Always-in rolled LEAPS benchmark: **{bm.get('total_return', float('nan')):.1%}** "
            f"total, CAGR {bm.get('cagr', float('nan')):.1%}, max DD {bm.get('max_drawdown', float('nan')):.1%}."
        )
        lines.append("")
    for i, result in enumerate(top[:3], start=1):
        m = result.metrics
        beat = ""
        if baseline:
            beat = (
                "beat"
                if m.get("total_return", 0) > baseline.metrics.get("total_return", 0)
                else "did not beat"
            )
            beat = f" It {beat} the always-in benchmark on total return."
        lines += [
            f"### {i}. {result.title} (`{result.name}`)",
            "",
            result.thesis,
            "",
            f"Return **{m.get('total_return', float('nan')):.1%}**, CAGR {m.get('cagr', float('nan')):.1%}, "
            f"max DD {m.get('max_drawdown', float('nan')):.1%}, {int(m.get('trade_count', 0))} trades, "
            f"win rate {m.get('win_rate', 0):.0%}, avg hold {m.get('avg_hold_bars', 0):.0f} sessions.{beat}",
            "",
            "| Entry | Exit | Spot in → out | Net | Exit |",
            "|---|---|---|---:|---|",
        ]
        for trade in result.trades:
            lines.append(
                f"| {trade.entry_date} | {trade.exit_date} | "
                f"{trade.spot_entry:.1f} → {trade.spot_exit:.1f} | "
                f"{trade.net_return:.1%} | {trade.reason} |"
            )
        lines.append("")
    return "\n".join(lines)


def discover_leaps(refresh: bool = False, out_dir: Path | None = None) -> dict:
    prices = load_universe(refresh=refresh)
    features = build_leaps_features(prices)
    window = _slice(features, COMMON_START)
    spec = LeapsSpec()
    study = run_event_study(window, spec)
    results = run_all_leaps(window, prices, spec=spec)
    baseline = next((r for r in results if r.name == "always_in_leaps"), None)
    ranked_all = sorted(results, key=lambda r: r.metrics.get("total_return", float("-inf")), reverse=True)
    top = rank_entry_algorithms(results)
    text = format_ranking(ranked_all, baseline, top)
    study_text = format_event_study(study)
    payload = {
        "window_start": COMMON_START,
        "data": snapshot_meta(prices),
        "event_study": [
            {"name": s.name, "n": s.n, "horizons": {str(k): v for k, v in s.horizons.items()}}
            for s in study
        ],
        "algorithms": [_result_payload(r) for r in ranked_all],
        "top3": [r.name for r in top[:3]],
    }
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "leaps_ranking.md").write_text(text + "\n")
        (out_dir / "event_study.md").write_text(study_text + "\n")
        write_json(out_dir / "leaps_ranking.json", payload)
    return {"text": text, "study": study_text, "payload": payload, "top": top[:3]}
