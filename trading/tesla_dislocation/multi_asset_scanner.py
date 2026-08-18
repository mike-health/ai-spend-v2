"""Multi-asset scanner for single-stock leveraged ETF dislocations and short-dated call gamma opportunities."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import urllib.request
from typing import Any
import numpy as np
import pandas as pd


@dataclass(frozen=True)
class DislocationScanResult:
    underlying: str
    derivative: str
    underlying_price: float
    derivative_price: float
    underlying_1d_pct: float
    derivative_1d_pct: float
    underlying_5d_pct: float
    gap_z_score: float
    is_dislocated: bool
    setup_name: str
    action: str


PAIRS_TO_TRACK = (
    ("TSLA", "TSLL", "Tesla 2x Bull"),
    ("TSLA", "TSLR", "Tesla 2x GraniteShares"),
    ("NVDA", "NVDL", "Nvidia 2x Bull"),
    ("COIN", "CONL", "Coinbase 2x Bull"),
    ("MSTR", "MSTX", "MicroStrategy 2x Bull"),
    ("MU", "MULL", "Micron 2x Bull"),
)


def fetch_series(sym: str) -> pd.Series | None:
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=3mo&interval=1d"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            res = data["chart"]["result"][0]
            timestamps = res["timestamp"]
            closes = res["indicators"]["quote"][0]["close"]
            df = pd.DataFrame({"close": closes}, index=pd.to_datetime(timestamps, unit="s"))
            return df["close"].dropna()
    except Exception:
        return None


def calculate_10d_gap_z(under: pd.Series, deriv: pd.Series, leverage: float = 2.0) -> float | None:
    df = pd.concat([under.rename("under"), deriv.rename("deriv")], axis=1).dropna()
    if len(df) < 20:
        return None
    
    gaps = []
    w = 10
    for i in range(len(df)):
        if i < w:
            gaps.append(np.nan)
        else:
            sub_u = df["under"].iloc[i - w : i + 1].pct_change().dropna()
            sub_d = df["deriv"].iloc[i - w : i + 1].pct_change().dropna()
            th = (1 + leverage * sub_u).prod() - 1
            ac = (1 + sub_d).prod() - 1
            gaps.append(ac - th)
    gap_s = pd.Series(gaps, index=df.index)
    roll_mean = gap_s.rolling(30, min_periods=15).mean()
    roll_std = gap_s.rolling(30, min_periods=15).std()
    z = (gap_s - roll_mean) / roll_std
    last_z = z.iloc[-1]
    return float(last_z) if np.isfinite(last_z) else None


def scan_all_leveraged_pairs() -> list[DislocationScanResult]:
    results: list[DislocationScanResult] = []
    for under, deriv, name in PAIRS_TO_TRACK:
        s_u = fetch_series(under)
        s_d = fetch_series(deriv)
        if s_u is None or s_d is None:
            continue
        
        z = calculate_10d_gap_z(s_u, s_d)
        if z is None:
            continue
            
        r_u_1d = float((s_u.iloc[-1] / s_u.iloc[-2] - 1) * 100)
        r_d_1d = float((s_d.iloc[-1] / s_d.iloc[-2] - 1) * 100)
        r_u_5d = float((s_u.iloc[-1] / s_u.iloc[-6] - 1) * 100) if len(s_u) >= 6 else 0.0
        
        is_dislocated = z <= -1.50
        action = "ARM_GAMMA_ENTRY" if is_dislocated else "STANDBY_NO_GAP"
        
        results.append(
            DislocationScanResult(
                underlying=under,
                derivative=deriv,
                underlying_price=round(float(s_u.iloc[-1]), 2),
                derivative_price=round(float(s_d.iloc[-1]), 2),
                underlying_1d_pct=round(r_u_1d, 2),
                derivative_1d_pct=round(r_d_1d, 2),
                underlying_5d_pct=round(r_u_5d, 2),
                gap_z_score=round(z, 2),
                is_dislocated=is_dislocated,
                setup_name=name,
                action=action,
            )
        )
    return results
