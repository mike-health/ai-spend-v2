from __future__ import annotations

import pandas as pd

from tesla_dislocation.events import event_flags, third_friday


def test_third_friday_known_opex():
    assert third_friday(2024, 4) == pd.Timestamp("2024-04-19").date()


def test_earnings_reaction_is_next_session_window():
    idx = pd.bdate_range("2024-04-22", periods=8)
    flags = event_flags(idx)
    # 2024-04-23 is an AMC print; post_earnings is 1-5 calendar days after.
    after = flags.loc["2024-04-24":"2024-04-26"]
    assert after["post_earnings"].any()
    assert flags.loc["2024-04-23", "is_earnings"]
