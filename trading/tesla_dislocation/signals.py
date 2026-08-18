"""Entry and exit rules for the first testable algorithm."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .config import StrategyConfig


@dataclass(frozen=True)
class Signal:
    date: pd.Timestamp
    side: str
    score: float
    reason: str


def generate_signals(features: pd.DataFrame, config: StrategyConfig | None = None) -> pd.DataFrame:
    """Mark bars where a new long may open or an open long should close.

    Position state is not applied here beyond a simple one-position machine so
    the backtester and the live scanner share the same rule table.
    """
    config = config or StrategyConfig()
    config.validate()
    out = features.copy()
    score = out["score"]

    entry_ok = score <= config.entry_z
    if config.require_significant_down:
        entry_ok = entry_ok & out["sig_down"].astype(bool)
    if config.trend_filter:
        entry_ok = entry_ok & out["under_above_trend"].astype(bool)

    exit_mean_revert = score >= config.exit_z
    out["entry_raw"] = entry_ok.fillna(False)
    out["exit_raw"] = exit_mean_revert.fillna(False)

    in_pos = False
    held = 0
    entry_px = float("nan")
    actions: list[str] = []
    reasons: list[str] = []
    for i in range(len(out)):
        row = out.iloc[i]
        action = "hold"
        reason = ""
        if not in_pos:
            if bool(row["entry_raw"]):
                in_pos = True
                held = 0
                entry_px = float(row["derivative"])
                action = "enter"
                reason = (
                    f"score={row['score']:.2f}<= {config.entry_z}"
                    + ("; significant down bar" if config.require_significant_down else "")
                )
        else:
            held += 1
            px = float(row["derivative"])
            ret = px / entry_px - 1.0 if entry_px else 0.0
            if ret <= -config.stop_pct:
                action, reason, in_pos = "exit", f"stop {ret:.1%}", False
            elif ret >= config.take_pct:
                action, reason, in_pos = "exit", f"take-profit {ret:.1%}", False
            elif held >= config.max_hold_bars:
                action, reason, in_pos = "exit", f"time-stop {held} bars", False
            elif bool(row["exit_raw"]):
                action, reason, in_pos = "exit", f"mean-revert score={row['score']:.2f}", False
            if not in_pos:
                held = 0
                entry_px = float("nan")
        actions.append(action)
        reasons.append(reason)

    out["action"] = actions
    out["reason"] = reasons
    out["in_position"] = _positions_from_actions(actions)
    return out


def _positions_from_actions(actions: list[str]) -> list[bool]:
    in_pos = False
    flags = []
    for action in actions:
        if action == "enter":
            in_pos = True
        elif action == "exit":
            in_pos = False
        flags.append(in_pos)
    return flags


def latest_signal(features: pd.DataFrame, config: StrategyConfig | None = None) -> Signal:
    marked = generate_signals(features, config)
    last = marked.iloc[-1]
    side = str(last["action"])
    if side == "hold":
        side = "long" if bool(last["in_position"]) else "flat"
    return Signal(
        date=marked.index[-1],
        side=side,
        score=float(last["score"]) if pd.notna(last["score"]) else float("nan"),
        reason=str(last["reason"] or last["action"]),
    )
