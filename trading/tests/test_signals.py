from __future__ import annotations

import numpy as np
import pandas as pd

from tesla_dislocation.config import StrategyConfig
from tesla_dislocation.signals import generate_signals


def _feature_frame(scores: list[float], downs: list[bool] | None = None) -> pd.DataFrame:
    idx = pd.bdate_range("2023-01-02", periods=len(scores))
    downs = downs or [True] * len(scores)
    close = pd.Series(10.0, index=idx)
    close.iloc[5:8] = [9.0, 8.5, 9.5]
    return pd.DataFrame(
        {
            "score": scores,
            "sig_down": downs,
            "under_above_trend": True,
            "derivative": close,
        },
        index=idx,
    )


def test_enters_when_score_and_down_bar_align():
    scores = [0.0] * 6 + [-2.2] + [0.1] * 5
    downs = [False] * 6 + [True] + [False] * 5
    marked = generate_signals(
        _feature_frame(scores, downs),
        StrategyConfig(entry_z=-1.75, exit_z=0.0, require_significant_down=True, max_hold_bars=20),
    )
    assert (marked["action"] == "enter").sum() == 1
    assert marked.loc[marked["action"] == "enter", "score"].iloc[0] <= -1.75


def test_blocks_entry_without_significant_down_when_required():
    scores = [0.0] * 6 + [-2.2] + [0.1] * 5
    downs = [False] * len(scores)
    marked = generate_signals(
        _feature_frame(scores, downs),
        StrategyConfig(entry_z=-1.75, require_significant_down=True),
    )
    assert (marked["action"] == "enter").sum() == 0


def test_time_stop_exits():
    scores = [-2.5] + [-2.0] * 8
    marked = generate_signals(
        _feature_frame(scores, [True] * len(scores)),
        StrategyConfig(
            entry_z=-1.75,
            exit_z=5.0,
            require_significant_down=True,
            max_hold_bars=3,
            stop_pct=0.9,
            take_pct=9.0,
        ),
    )
    assert "time-stop" in " ".join(marked["reason"].astype(str))


def test_config_rejects_bad_weights():
    try:
        StrategyConfig(weight_leverage_gap=1.0, weight_log_residual=0.5).validate()
    except ValueError as exc:
        assert "weights" in str(exc)
    else:
        raise AssertionError("expected validate() to fail")
