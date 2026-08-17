"""Tesla event calendar and session flags.

Earnings dates are after-close prints, so the first tradable reaction is the
next session. Delivery windows are the first five sessions of Jan/Apr/Jul/Oct
rather than a single headline day (Tesla's print date moves around).
"""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd

# After-close Tesla earnings. Next session is the reaction day.
EARNINGS_AMC: tuple[date, ...] = (
    date(2020, 1, 29),
    date(2020, 4, 29),
    date(2020, 7, 22),
    date(2020, 10, 21),
    date(2021, 1, 27),
    date(2021, 4, 26),
    date(2021, 7, 26),
    date(2021, 10, 20),
    date(2022, 1, 26),
    date(2022, 4, 20),
    date(2022, 7, 20),
    date(2022, 10, 19),
    date(2023, 1, 25),
    date(2023, 4, 19),
    date(2023, 7, 19),
    date(2023, 10, 18),
    date(2024, 1, 24),
    date(2024, 4, 23),
    date(2024, 7, 23),
    date(2024, 10, 23),
    date(2025, 1, 29),
    date(2025, 4, 22),
    date(2025, 7, 23),
    date(2025, 10, 22),
    date(2026, 1, 28),
    date(2026, 4, 22),
    date(2026, 7, 22),
)

SPLITS: tuple[date, ...] = (date(2020, 8, 31), date(2022, 8, 25))


def _as_date(ts: pd.Timestamp) -> date:
    return pd.Timestamp(ts).date()


def third_friday(year: int, month: int) -> date:
    first = date(year, month, 1)
    # Friday is weekday 4. Days until first Friday:
    offset = (4 - first.weekday()) % 7
    return date(year, month, 1 + offset + 14)


def event_flags(index: pd.DatetimeIndex) -> pd.DataFrame:
    """Boolean / integer event features aligned to a trading calendar."""
    sessions = pd.DatetimeIndex(pd.to_datetime(index).normalize())
    session_dates = [_as_date(ts) for ts in sessions]
    earnings = set(EARNINGS_AMC)
    splits = set(SPLITS)

    is_earnings = np.array([d in earnings for d in session_dates], dtype=bool)
    is_split = np.array([d in splits for d in session_dates], dtype=bool)
    is_opex = np.array(
        [d == third_friday(d.year, d.month) for d in session_dates],
        dtype=bool,
    )
    delivery = np.array(
        [d.month in (1, 4, 7, 10) and d.day <= 8 for d in session_dates],
        dtype=bool,
    )

    days_since_earnings = np.full(len(sessions), 99, dtype=int)
    days_to_earnings = np.full(len(sessions), 99, dtype=int)
    earnings_ts = pd.DatetimeIndex([pd.Timestamp(d) for d in EARNINGS_AMC])
    for i, ts in enumerate(sessions):
        past = earnings_ts[earnings_ts <= ts]
        future = earnings_ts[earnings_ts > ts]
        if len(past):
            days_since_earnings[i] = int((ts - past.max()).days)
        if len(future):
            days_to_earnings[i] = int((future.min() - ts).days)

    return pd.DataFrame(
        {
            "is_earnings": is_earnings,
            "is_split": is_split,
            "is_opex": is_opex,
            "delivery_window": delivery,
            "days_since_earnings": days_since_earnings,
            "days_to_earnings": days_to_earnings,
            "pre_earnings": days_to_earnings <= 3,
            "post_earnings": (days_since_earnings >= 1) & (days_since_earnings <= 5),
        },
        index=sessions,
    )
