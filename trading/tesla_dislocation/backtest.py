"""Next-open backtest for overlay (TSLA↔TSLL) and tactical (cash↔TSLL) modes."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .config import StrategyConfig
from .features import build_feature_frame
from .signals import generate_signals


@dataclass
class Trade:
    entry_date: str
    exit_date: str
    entry_price: float
    exit_price: float
    bars: int
    gross_return: float
    net_return: float
    reason: str
    score_at_entry: float


@dataclass
class BacktestResult:
    mode: str
    timeframe: str
    equity: pd.Series
    buy_hold_underlying: pd.Series
    buy_hold_derivative: pd.Series
    trades: list[Trade] = field(default_factory=list)
    metrics: dict[str, float] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    def summary(self) -> str:
        lines = [
            f"mode={self.mode} timeframe={self.timeframe}",
            *[f"{k}={v:.4f}" if isinstance(v, float) else f"{k}={v}" for k, v in self.metrics.items()],
            f"trades={len(self.trades)}",
        ]
        return "\n".join(lines)


def _fee_rate(config: StrategyConfig) -> float:
    return config.fee_bps / 10_000.0


def _max_drawdown(equity: pd.Series) -> float:
    peak = equity.cummax()
    dd = equity / peak - 1.0
    return float(dd.min()) if len(dd) else 0.0


def _ann_factor(timeframe: str) -> float:
    return 52.0 if timeframe == "weekly" else 252.0


def _metrics(equity: pd.Series, trades: list[Trade], timeframe: str) -> dict[str, float]:
    rets = equity.pct_change().dropna()
    ann = _ann_factor(timeframe)
    if equity.empty or float(equity.iloc[0]) == 0:
        return {}
    total = float(equity.iloc[-1] / equity.iloc[0] - 1.0)
    calendar_days = max((equity.index[-1] - equity.index[0]).days, 1)
    years = max(calendar_days / 365.25, 1e-9)
    cagr = (1.0 + total) ** (1.0 / years) - 1.0 if years > 0 and (1.0 + total) > 0 else float("nan")
    vol = float(rets.std(ddof=1) * np.sqrt(ann)) if len(rets) > 2 else float("nan")
    sharpe = float((rets.mean() * ann) / vol) if vol and vol > 0 else float("nan")
    wins = [t for t in trades if t.net_return > 0]
    losses = [t for t in trades if t.net_return <= 0]
    avg_win = float(np.mean([t.net_return for t in wins])) if wins else 0.0
    avg_loss = float(np.mean([t.net_return for t in losses])) if losses else 0.0
    profit_factor = (
        float(sum(t.net_return for t in wins) / abs(sum(t.net_return for t in losses)))
        if losses and sum(t.net_return for t in losses) != 0
        else float("inf") if wins else 0.0
    )
    return {
        "total_return": total,
        "cagr": cagr,
        "max_drawdown": _max_drawdown(equity),
        "ann_vol": vol,
        "sharpe": sharpe,
        "trade_count": float(len(trades)),
        "win_rate": float(len(wins) / len(trades)) if trades else 0.0,
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "profit_factor": profit_factor,
        "avg_hold_bars": float(np.mean([t.bars for t in trades])) if trades else 0.0,
    }


def _buy_hold(close: pd.Series, start_equity: float) -> pd.Series:
    return start_equity * close / close.iloc[0]


def run_backtest(
    prices: dict,
    config: StrategyConfig | None = None,
    features: pd.DataFrame | None = None,
) -> BacktestResult:
    config = config or StrategyConfig()
    config.validate()
    if features is None:
        features = build_feature_frame(prices, config)
    marked = generate_signals(features, config)

    under_ohlc = prices[config.universe.underlying].frame
    deriv_ohlc = prices[config.universe.derivative].frame
    if config.timeframe == "weekly":
        from .features import _to_weekly

        under_ohlc = _to_weekly(under_ohlc)
        deriv_ohlc = _to_weekly(deriv_ohlc)

    idx = marked.index.intersection(under_ohlc.index).intersection(deriv_ohlc.index)
    marked = marked.loc[idx]
    under_ohlc = under_ohlc.loc[idx]
    deriv_ohlc = deriv_ohlc.loc[idx]

    fee = _fee_rate(config)
    # Overlay switches pay two legs (sell current, buy next). Tactical pays one.
    switch_fee = 2.0 * fee if config.mode == "overlay" else fee

    equity = np.full(len(idx), np.nan)
    cash = config.starting_equity
    holding = "underlying" if config.mode == "overlay" else "cash"
    pending: str | None = None
    entry_px = float("nan")
    entry_i = -1
    entry_score = float("nan")
    trades: list[Trade] = []
    notes = [
        "Fills at next session open after a close signal.",
        "Stops / take-profits decided on close, filled next open (gap risk included).",
        f"Fee assumption: {config.fee_bps:.1f} bps per leg"
        + (" (two legs on each overlay switch)." if config.mode == "overlay" else "."),
        "Paper/live fills will be worse: no slippage model beyond the fee.",
    ]

    def mark_price(asset: str, i: int) -> float:
        if asset == "underlying":
            return float(under_ohlc["close"].iloc[i])
        if asset == "derivative":
            return float(deriv_ohlc["close"].iloc[i])
        return 1.0

    def open_price(asset: str, i: int) -> float:
        if asset == "underlying":
            return float(under_ohlc["open"].iloc[i])
        if asset == "derivative":
            return float(deriv_ohlc["open"].iloc[i])
        return 1.0

    units = 0.0
    if holding == "underlying":
        units = cash / float(under_ohlc["open"].iloc[0])
        cash = 0.0
    elif holding == "derivative":
        units = cash / float(deriv_ohlc["open"].iloc[0])
        cash = 0.0

    for i, ts in enumerate(idx):
        if pending and i > 0:
            new_asset = pending
            pending = None
            # Liquidate current holding at today's open, pay switch fee, buy new.
            if holding == "cash":
                liquidated = cash
            else:
                liquidated = units * open_price(holding, i)
            liquidated *= 1.0 - switch_fee
            if holding == "derivative" and entry_i >= 0:
                exit_px = open_price("derivative", i)
                gross = exit_px / entry_px - 1.0
                trades.append(
                    Trade(
                        entry_date=str(idx[entry_i].date()),
                        exit_date=str(ts.date()),
                        entry_price=entry_px,
                        exit_price=exit_px,
                        bars=i - entry_i,
                        gross_return=gross,
                        net_return=(1.0 + gross) * (1.0 - fee) * (1.0 - fee) - 1.0,
                        reason=str(marked["reason"].iloc[i - 1] or "exit"),
                        score_at_entry=entry_score,
                    )
                )
                entry_i = -1
            holding = new_asset
            if holding == "cash":
                cash = liquidated
                units = 0.0
            else:
                px = open_price(holding, i)
                units = liquidated / px
                cash = 0.0
                if holding == "derivative":
                    entry_px = px
                    entry_i = i
                    entry_score = float(marked["score"].iloc[i - 1])

        if holding == "cash":
            equity[i] = cash
        else:
            equity[i] = units * mark_price(holding, i)

        action = marked["action"].iloc[i]
        if action == "enter" and holding != "derivative":
            pending = "derivative"
        elif action == "exit" and holding == "derivative":
            pending = "underlying" if config.mode == "overlay" else "cash"

    # Flatten a leftover pending switch on the last bar at last close.
    if pending and len(idx):
        i = len(idx) - 1
        if holding != "cash":
            liquidated = units * mark_price(holding, i) * (1.0 - switch_fee)
        else:
            liquidated = cash
        equity[i] = liquidated

    eq = pd.Series(equity, index=idx, name="equity").ffill()
    under_bh = _buy_hold(under_ohlc["close"], config.starting_equity)
    deriv_bh = _buy_hold(deriv_ohlc["close"], config.starting_equity)
    metrics = _metrics(eq, trades, config.timeframe)
    metrics["buy_hold_underlying"] = float(under_bh.iloc[-1] / under_bh.iloc[0] - 1.0)
    metrics["buy_hold_derivative"] = float(deriv_bh.iloc[-1] / deriv_bh.iloc[0] - 1.0)
    metrics["buy_hold_underlying_dd"] = _max_drawdown(under_bh)
    metrics["buy_hold_derivative_dd"] = _max_drawdown(deriv_bh)
    metrics["excess_vs_underlying"] = metrics["total_return"] - metrics["buy_hold_underlying"]
    return BacktestResult(
        mode=config.mode,
        timeframe=config.timeframe,
        equity=eq,
        buy_hold_underlying=under_bh,
        buy_hold_derivative=deriv_bh,
        trades=trades,
        metrics=metrics,
        notes=notes,
    )
