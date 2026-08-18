"""Market data: Yahoo chart API with on-disk cache and split-adjusted OHLC."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

from .config import UniverseConfig

DEFAULT_CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "cache"
DEFAULT_SNAPSHOT_DIR = Path(__file__).resolve().parent.parent / "data" / "snapshot"
YAHOO_CHART = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
USER_AGENT = "Mozilla/5.0 (compatible; tesla-dislocation/0.1; research)"


@dataclass(frozen=True)
class PriceFrame:
    """Split-adjusted OHLCV for one ticker, indexed by session date."""

    ticker: str
    frame: pd.DataFrame

    @property
    def close(self) -> pd.Series:
        return self.frame["close"]


def _get(url: str, timeout: int = 30) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def _yahoo_query(symbol: str, start: datetime, end: datetime) -> str:
    period1 = int(start.replace(tzinfo=timezone.utc).timestamp())
    period2 = int(end.replace(tzinfo=timezone.utc).timestamp())
    return (
        f"{YAHOO_CHART.format(symbol=symbol)}"
        f"?interval=1d&period1={period1}&period2={period2}&events=div%2Csplit"
    )


def fetch_yahoo_daily(
    symbol: str,
    start: datetime | None = None,
    end: datetime | None = None,
) -> pd.DataFrame:
    """Download daily bars and return split-adjusted OHLC plus volume.

    Yahoo's ``range=max`` downsamples to weekly/monthly. Explicit period
    timestamps keep interval=1d as true daily bars.
    """
    start = start or datetime(2018, 1, 1)
    end = end or datetime.now(timezone.utc).replace(tzinfo=None)
    query = _yahoo_query(symbol, start, end)
    payload = json.loads(_get(query))
    result = (payload.get("chart") or {}).get("result")
    if not result:
        error = (payload.get("chart") or {}).get("error")
        raise RuntimeError(f"Yahoo returned no chart for {symbol}: {error}")
    block = result[0]
    timestamps = block.get("timestamp") or []
    quote = (block.get("indicators") or {}).get("quote") or [{}]
    adj = (block.get("indicators") or {}).get("adjclose") or [{}]
    raw_close = np.array(quote[0].get("close") or [], dtype=float)
    adj_close = np.array(adj[0].get("adjclose") or raw_close, dtype=float)
    raw_open = np.array(quote[0].get("open") or raw_close, dtype=float)
    raw_high = np.array(quote[0].get("high") or raw_close, dtype=float)
    raw_low = np.array(quote[0].get("low") or raw_close, dtype=float)
    volume = np.array(quote[0].get("volume") or [np.nan] * len(raw_close), dtype=float)

    factor = np.divide(
        adj_close,
        raw_close,
        out=np.ones_like(adj_close),
        where=np.isfinite(raw_close) & (raw_close != 0),
    )
    index = pd.to_datetime(timestamps, unit="s", utc=True).tz_convert(None).normalize()
    frame = pd.DataFrame(
        {
            "open": raw_open * factor,
            "high": raw_high * factor,
            "low": raw_low * factor,
            "close": adj_close,
            "volume": volume,
        },
        index=index,
    )
    frame = frame[~frame.index.duplicated(keep="last")].sort_index()
    frame = frame.dropna(subset=["close"])
    return frame


def _cache_path(cache_dir: Path, symbol: str) -> Path:
    return cache_dir / f"{symbol.upper()}.csv"


def looks_daily(frame: pd.DataFrame) -> bool:
    """Reject weekly/monthly leftovers from Yahoo range=max downloads."""
    if frame is None or len(frame) < 30:
        return False
    span = (frame.index.max() - frame.index.min()).days
    if span <= 0:
        return False
    return (len(frame) / span) > 0.4


def load_or_fetch(
    symbol: str,
    cache_dir: Path | None = None,
    refresh: bool = False,
) -> PriceFrame:
    cache_dir = cache_dir or DEFAULT_CACHE_DIR
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = _cache_path(cache_dir, symbol)
    if path.exists() and not refresh:
        frame = pd.read_csv(path, index_col=0, parse_dates=True)
        if looks_daily(frame):
            return PriceFrame(symbol.upper(), frame)
    snapshot = DEFAULT_SNAPSHOT_DIR / f"{symbol.upper()}.csv"
    if snapshot.exists() and not refresh:
        frame = pd.read_csv(snapshot, index_col=0, parse_dates=True)
        if looks_daily(frame):
            frame.to_csv(path)
            return PriceFrame(symbol.upper(), frame)
    frame = fetch_yahoo_daily(symbol)
    frame.to_csv(path)
    return PriceFrame(symbol.upper(), frame)


def load_universe(
    universe: UniverseConfig | None = None,
    cache_dir: Path | None = None,
    refresh: bool = False,
    pause_s: float = 0.4,
) -> dict[str, PriceFrame]:
    """Fetch required tickers; skip optional tickers that fail."""
    universe = universe or UniverseConfig()
    loaded: dict[str, PriceFrame] = {}
    errors: dict[str, str] = {}
    for i, ticker in enumerate(universe.all_tickers):
        if i:
            time.sleep(pause_s)
        try:
            loaded[ticker] = load_or_fetch(ticker, cache_dir=cache_dir, refresh=refresh)
        except (RuntimeError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            errors[ticker] = str(exc)
            if ticker in universe.required:
                raise RuntimeError(f"required ticker {ticker} failed: {exc}") from exc
    if errors:
        loaded["_errors"] = errors  # type: ignore[assignment]
    return {k: v for k, v in loaded.items() if k != "_errors"}


def aligned_closes(prices: dict[str, PriceFrame], tickers: Iterable[str]) -> pd.DataFrame:
    series = []
    for ticker in tickers:
        if ticker not in prices:
            continue
        close = prices[ticker].close.rename(ticker)
        series.append(close)
    if not series:
        raise ValueError("no prices to align")
    frame = pd.concat(series, axis=1).sort_index()
    return frame.dropna(how="any")


def aligned_ohlc(prices: dict[str, PriceFrame], ticker: str) -> pd.DataFrame:
    if ticker not in prices:
        raise KeyError(ticker)
    return prices[ticker].frame.copy()


def snapshot_meta(prices: dict[str, PriceFrame]) -> dict[str, object]:
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "tickers": {
            ticker: {
                "rows": int(len(frame.frame)),
                "start": str(frame.frame.index.min().date()),
                "end": str(frame.frame.index.max().date()),
                "last_close": float(frame.close.iloc[-1]),
            }
            for ticker, frame in prices.items()
        },
    }
