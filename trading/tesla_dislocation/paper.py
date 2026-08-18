"""Optional Kraken paper hook.

TSLL is a US-listed ETF and is not expected on Kraken. Tesla xStocks, if
listed, can paper-trade the overlay's TSLA leg only. This module never
places live orders.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from typing import Any

from .scan import ScanResult

# Best-effort mapping. Update when Kraken lists additional xStocks.
KRAKEN_SYMBOLS = {
    "TSLA": ("TSLAX", "TSLAUSD", "TSLA/USD"),
}


def kraken_available() -> bool:
    return shutil.which("kraken") is not None


def _run(args: list[str]) -> dict[str, Any] | None:
    if not kraken_available():
        return None
    try:
        completed = subprocess.run(
            ["kraken", *args, "-o", "json"],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if completed.returncode != 0:
        return None
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError:
        return None


def resolve_kraken_pair(ticker: str) -> str | None:
    for candidate in KRAKEN_SYMBOLS.get(ticker, ()):
        payload = _run(["pairs", "--pair", candidate])
        if payload:
            return candidate
    return None


def paper_plan(scan_result: ScanResult, usd_notional: float = 1000.0) -> dict[str, Any]:
    """Describe a paper trade. Does not execute."""
    pair = resolve_kraken_pair(scan_result.underlying)
    return {
        "executable_on_kraken": bool(pair) and scan_result.derivative == scan_result.underlying,
        "reason": (
            "Kraken can paper the TSLA xStock if listed, but TSLL is a "
            "brokerage ETF. Run the algorithm against a US broker for the "
            "derivative sleeve; use Kraken paper only after a listed pair exists."
        ),
        "suggested_pair": pair,
        "scan": {
            "as_of": scan_result.as_of,
            "would_enter": scan_result.would_enter,
            "score": scan_result.score,
            "action": scan_result.action,
        },
        "notional_usd": usd_notional,
        "commands_if_listed": [
            "kraken paper init --balance 10000 --currency USD -o json",
            f"kraken paper buy {pair or 'PAIR'} <qty> -o json",
        ],
    }
