"""Universe and strategy parameters.

SpaceX is not publicly tradable. RKLB is the public space tandem proxy until
a SpaceX listing or tokenized share exists. TSLL is the primary 2x Tesla
derivative; TSLR is an optional second 2x product with a shorter history.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Literal


Mode = Literal["overlay", "tactical"]
Timeframe = Literal["daily", "weekly"]


@dataclass(frozen=True)
class UniverseConfig:
    """Tickers the model is allowed to reason about."""

    underlying: str = "TSLA"
    derivative: str = "TSLL"
    derivative_leverage: float = 2.0
    alternate_derivatives: tuple[str, ...] = ("TSLR",)
    tandem: tuple[str, ...] = ("QQQ", "ARKK", "RKLB")
    # Documented, not fetched until they exist as listed products.
    watchlist_unlisted: tuple[str, ...] = ("SPACEX",)

    @property
    def required(self) -> tuple[str, ...]:
        return (self.underlying, self.derivative)

    @property
    def optional(self) -> tuple[str, ...]:
        return self.alternate_derivatives + self.tandem

    @property
    def all_tickers(self) -> tuple[str, ...]:
        seen: list[str] = []
        for ticker in self.required + self.optional:
            if ticker not in seen:
                seen.append(ticker)
        return tuple(seen)


@dataclass(frozen=True)
class StrategyConfig:
    """Default parameters for the first testable algorithm.

    Tuned to be conservative: next-open fills, modest z-score threshold, hard
    stop, and a time stop so a broken dislocation cannot become a long-term
    TSLL hold (vol decay works against multi-month leveraged holds).
    """

    universe: UniverseConfig = field(default_factory=UniverseConfig)
    mode: Mode = "overlay"
    timeframe: Timeframe = "daily"

    # Feature windows
    gap_window: int = 10
    z_lookback: int = 60
    trend_span: int = 20
    tandem_window: int = 40
    pa_vol_lookback: int = 20
    pa_sigma: float = 1.5
    volume_spike: float = 2.0
    min_periods: int = 30

    # Composite weights (must sum to 1). Negative score = cheap derivative.
    weight_leverage_gap: float = 0.35
    weight_log_residual: float = 0.25
    weight_rel_potential: float = 0.20
    weight_tandem: float = 0.20

    # Signals
    entry_z: float = -1.75
    exit_z: float = 0.0
    require_significant_down: bool = True
    trend_filter: bool = False
    trend_filter_span: int = 50

    # Risk
    max_hold_bars: int = 15
    stop_pct: float = 0.12
    take_pct: float = 0.18
    fee_bps: float = 10.0
    starting_equity: float = 10_000.0

    def weekly(self) -> "StrategyConfig":
        """Weekly variant: slower residual, longer hold, wider stops."""
        return replace(
            self,
            timeframe="weekly",
            gap_window=4,
            z_lookback=26,
            trend_span=10,
            tandem_window=16,
            pa_vol_lookback=10,
            min_periods=16,
            max_hold_bars=6,
            stop_pct=0.18,
            take_pct=0.25,
            trend_filter_span=20,
        )

    def validate(self) -> None:
        weights = (
            self.weight_leverage_gap
            + self.weight_log_residual
            + self.weight_rel_potential
            + self.weight_tandem
        )
        if abs(weights - 1.0) > 1e-6:
            raise ValueError(f"composite weights must sum to 1, got {weights}")
        if self.entry_z >= self.exit_z:
            raise ValueError("entry_z must be below exit_z")
        if self.gap_window < 2:
            raise ValueError("gap_window must be >= 2")
        if self.fee_bps < 0:
            raise ValueError("fee_bps must be >= 0")
