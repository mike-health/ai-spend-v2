"""Human-readable and JSON reports for scans and backtests."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .backtest import BacktestResult, Trade
from .scan import ScanResult


def _trade_row(trade: Trade) -> dict:
    return {
        "entry_date": trade.entry_date,
        "exit_date": trade.exit_date,
        "entry_price": round(trade.entry_price, 4),
        "exit_price": round(trade.exit_price, 4),
        "bars": trade.bars,
        "gross_return": round(trade.gross_return, 4),
        "net_return": round(trade.net_return, 4),
        "reason": trade.reason,
        "score_at_entry": round(trade.score_at_entry, 3) if pd.notna(trade.score_at_entry) else None,
    }


def backtest_dict(result: BacktestResult) -> dict:
    return {
        "mode": result.mode,
        "timeframe": result.timeframe,
        "metrics": {k: (None if pd.isna(v) else v) for k, v in result.metrics.items()},
        "notes": result.notes,
        "trades": [_trade_row(t) for t in result.trades],
        "equity_end": float(result.equity.iloc[-1]) if len(result.equity) else None,
        "start": str(result.equity.index[0].date()) if len(result.equity) else None,
        "end": str(result.equity.index[-1].date()) if len(result.equity) else None,
    }


def format_backtest(result: BacktestResult) -> str:
    m = result.metrics
    lines = [
        f"# Backtest ({result.mode}, {result.timeframe})",
        "",
        f"Window: {result.equity.index[0].date()} → {result.equity.index[-1].date()}",
        "",
        "| Metric | Strategy | TSLA buy&hold | TSLL buy&hold |",
        "|---|---:|---:|---:|",
        f"| Total return | {m.get('total_return', float('nan')):.1%} | {m.get('buy_hold_underlying', float('nan')):.1%} | {m.get('buy_hold_derivative', float('nan')):.1%} |",
        f"| CAGR | {m.get('cagr', float('nan')):.1%} |  |  |",
        f"| Max drawdown | {m.get('max_drawdown', float('nan')):.1%} | {m.get('buy_hold_underlying_dd', float('nan')):.1%} | {m.get('buy_hold_derivative_dd', float('nan')):.1%} |",
        f"| Sharpe (rf=0) | {m.get('sharpe', float('nan')):.2f} |  |  |",
        f"| Excess vs TSLA | {m.get('excess_vs_underlying', float('nan')):.1%} |  |  |",
        "",
        f"Trades: {int(m.get('trade_count', 0))}  |  win rate {m.get('win_rate', 0):.1%}  |  "
        f"avg hold {m.get('avg_hold_bars', 0):.1f} bars  |  profit factor {m.get('profit_factor', 0):.2f}",
        "",
        "Notes:",
        *[f"- {note}" for note in result.notes],
        "",
        "## Trades",
        "",
    ]
    if not result.trades:
        lines.append("No trades.")
        return "\n".join(lines)
    lines.append("| Entry | Exit | Bars | Gross | Net | Exit reason | Entry score |")
    lines.append("|---|---|---:|---:|---:|---|---:|")
    for trade in result.trades:
        lines.append(
            f"| {trade.entry_date} | {trade.exit_date} | {trade.bars} | "
            f"{trade.gross_return:.1%} | {trade.net_return:.1%} | {trade.reason} | "
            f"{trade.score_at_entry:.2f} |"
        )
    return "\n".join(lines)


def format_scan(result: ScanResult) -> str:
    return "\n".join(
        [
            f"# Scan {result.as_of} ({result.timeframe})",
            "",
            f"{result.derivative} vs {result.underlying}",
            f"score={result.score:.2f}  leverage_z={result.z_leverage_gap:.2f}  "
            f"log_z={result.z_log_residual:.2f}  potential_z={result.z_rel_potential:.2f}  "
            f"tandem_z={result.z_tandem:.2f}",
            f"sig_down={result.sig_down}  volume_spike={result.volume_spike}  "
            f"under_above_trend={result.under_above_trend}",
            f"action={result.action}  would_enter={result.would_enter}",
            "",
            result.commentary,
        ]
    )


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str) + "\n")
