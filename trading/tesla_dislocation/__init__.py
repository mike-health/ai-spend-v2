"""Tesla / SpaceX-adjacent derivative dislocation model.

Long-term thesis stays on the underlying (TSLA, and SpaceX when it is
tradable). The algorithm only uses leveraged derivatives such as TSLL as a
tactical sleeve when they are unusually cheap versus the stock, their own
trend, and a tandem risk-factor basket.
"""

from .config import StrategyConfig, UniverseConfig
from .signals import Signal, generate_signals
from .backtest import BacktestResult, run_backtest

__all__ = [
    "StrategyConfig",
    "UniverseConfig",
    "Signal",
    "generate_signals",
    "BacktestResult",
    "run_backtest",
]
