"""Latest-bar scanner: is the derivative unusually cheap right now?"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd

from .config import StrategyConfig
from .features import build_feature_frame
from .signals import generate_signals


@dataclass
class ScanResult:
    as_of: str
    underlying: str
    derivative: str
    timeframe: str
    score: float
    z_leverage_gap: float
    z_log_residual: float
    z_rel_potential: float
    z_tandem: float
    sig_down: bool
    volume_spike: bool
    under_above_trend: bool
    action: str
    in_position: bool
    reason: str
    would_enter: bool
    commentary: str


def _f(value: object) -> float:
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return float("nan")
    return number


def scan(prices: dict, config: StrategyConfig | None = None) -> ScanResult:
    config = config or StrategyConfig()
    features = build_feature_frame(prices, config)
    marked = generate_signals(features, config)
    last = marked.iloc[-1]
    would_enter = bool(last["action"] == "enter" or (last["entry_raw"] and not last["in_position"]))
    # entry_raw on the last bar is the live decision even if generate_signals
    # already consumed it historically. Prefer the raw gate for "now".
    would_enter = bool(last["entry_raw"])
    commentary = _commentary(last, config)
    return ScanResult(
        as_of=str(marked.index[-1].date()),
        underlying=config.universe.underlying,
        derivative=config.universe.derivative,
        timeframe=config.timeframe,
        score=_f(last["score"]),
        z_leverage_gap=_f(last["z_leverage_gap"]),
        z_log_residual=_f(last["z_log_residual"]),
        z_rel_potential=_f(last["z_rel_potential"]),
        z_tandem=_f(last["z_tandem"]),
        sig_down=bool(last["sig_down"]),
        volume_spike=bool(last["volume_spike"]),
        under_above_trend=bool(last["under_above_trend"]),
        action=str(last["action"]),
        in_position=bool(last["in_position"]),
        reason=str(last["reason"]),
        would_enter=would_enter,
        commentary=commentary,
    )


def _commentary(row: pd.Series, config: StrategyConfig) -> str:
    parts = []
    score = _f(row["score"])
    if score <= config.entry_z:
        parts.append(
            f"Composite score {score:.2f} is at or below the entry threshold "
            f"({config.entry_z}). The derivative looks cheap versus its "
            "theoretical 2x path, trend, and tandem residual."
        )
    elif score <= config.entry_z + 0.5:
        parts.append(
            f"Composite score {score:.2f} is near the entry zone ({config.entry_z}) "
            "but not yet a full signal. Watch the next significant down bar."
        )
    else:
        parts.append(
            f"Composite score {score:.2f} is not dislocated. No tactical "
            f"{config.universe.derivative} entry from this model today."
        )
    if config.require_significant_down and not bool(row["sig_down"]):
        parts.append("Significant down-bar confirmation is missing.")
    if config.trend_filter and not bool(row["under_above_trend"]):
        parts.append("Underlying is below its trend filter; entries are blocked.")
    return " ".join(parts)


def scan_to_dict(result: ScanResult) -> dict:
    return asdict(result)
