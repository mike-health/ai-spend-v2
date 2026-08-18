# LEAPS entry algorithms — ranking

Window starts 2022-08-09 (TSLL listing) through the last snapshot session.
Each algorithm buys an 18-month ~0.70-delta Tesla call, one position at a
time, marked with Black-Scholes and a realized-vol IV proxy. **This is not
a live options tape.** Spreads, early assignment, and the real IV surface
are not modeled. Rank by total sleeve return. The always-in rolled
LEAPS book is the benchmark, not a timed entry rule.

| Rank | Algorithm | Return | CAGR | Max DD | Sharpe | Calmar | Trades | Win | PF |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2x path gap only | 117.0% | 21.2% | -43.6% | 0.78 | 0.49 | 12 | 50% | 3.03 |
| 2 | Derivative dislocation LEAPS | 69.1% | 14.0% | -26.4% | 0.56 | 0.53 | 3 | 100% | inf |
| 3 | Panic-volume failed breakdown | 28.2% | 6.4% | 0.0% | 0.77 | nan | 1 | 100% | inf |
| 4 | RSI oversold in a 200-day uptrend | 0.0% | 0.0% | 0.0% | nan | nan | 0 | 0% | 0.00 |
| 5 | Confirmed 2x-gap (down bar or failed breakdown) | -6.9% | -1.8% | -17.5% | -0.14 | -0.10 | 1 | 0% | 0.00 |
| 6 | Quality washout (score or RSI, vol not rich) | -8.7% | -2.2% | -61.5% | 0.09 | -0.04 | 3 | 33% | 1.43 |
| 7 | Post-earnings IV-crush hold | -27.3% | -7.6% | -63.3% | 0.11 | -0.12 | 7 | 57% | 1.37 |
| 8 | Cheap-vol dip in the long trend | -54.1% | -17.6% | -62.6% | -0.35 | -0.28 | 4 | 50% | 0.41 |
| 9 | Tandem-sector washout | -57.0% | -18.9% | -62.5% | -0.81 | -0.30 | 7 | 29% | 0.05 |
| 10 | Always-in rolled LEAPS (baseline) *(baseline)* | -72.5% | -27.4% | -94.2% | 0.58 | -0.29 | 4 | 25% | 1.09 |
| 11 | Monthly options-expiry drift | -78.4% | -31.7% | -85.8% | 0.21 | -0.37 | 23 | 43% | 1.25 |
| 12 | Delivery-window LEAPS | -87.9% | -40.8% | -93.6% | 0.02 | -0.44 | 16 | 44% | 0.89 |

## Three timed entry algorithms to keep

Always-in rolled LEAPS benchmark: **-72.5%** total, CAGR -27.4%, max DD -94.2%.

### 1. 2x path gap only (`leverage_gap_only`)

Buy when TSLL's 10-day path is at least 2σ cheap versus a perfect daily-reset 2× Tesla path. Ignores tandem and RSI.

Return **117.0%**, CAGR 21.2%, max DD -43.6%, 12 trades, win rate 50%, avg hold 7 sessions. It beat the always-in benchmark on total return.

| Entry | Exit | Spot in → out | Net | Exit |
|---|---|---|---:|---|
| 2023-01-30 | 2023-02-27 | 178.1 → 202.0 | 8.6% | rule exit |
| 2023-05-31 | 2023-06-21 | 199.8 → 275.1 | 102.5% | take-profit 99.0% |
| 2024-08-07 | 2024-08-08 | 200.8 → 195.7 | -8.3% | rule exit |
| 2025-01-06 | 2025-01-08 | 423.2 → 393.0 | -15.0% | rule exit |
| 2025-01-10 | 2025-01-29 | 391.4 → 395.2 | -15.1% | rule exit |
| 2025-03-17 | 2025-03-19 | 245.1 → 231.6 | -10.3% | rule exit |
| 2025-04-28 | 2025-04-29 | 289.0 → 285.5 | -3.1% | rule exit |
| 2025-08-07 | 2025-08-12 | 319.8 → 345.0 | 16.9% | rule exit |
| 2025-11-21 | 2025-12-16 | 402.3 → 472.2 | 28.0% | rule exit |
| 2026-05-04 | 2026-05-07 | 390.2 → 407.5 | 10.1% | rule exit |
| 2026-06-29 | 2026-06-30 | 381.8 → 406.0 | 11.8% | rule exit |
| 2026-07-06 | 2026-07-14 | 397.5 → 399.0 | -6.9% | rule exit |

### 2. Derivative dislocation LEAPS (`dislocation_leaps`)

Buy 18-month calls when TSLL is unusually cheap versus Tesla, its trend, and the tandem basket, on a significant down bar, and not inside three days of earnings.

Return **69.1%**, CAGR 14.0%, max DD -26.4%, 3 trades, win rate 100%, avg hold 10 sessions. It beat the always-in benchmark on total return.

| Entry | Exit | Spot in → out | Net | Exit |
|---|---|---|---:|---|
| 2024-04-03 | 2024-04-09 | 164.0 → 172.9 | 16.3% | rule exit |
| 2024-04-16 | 2024-04-25 | 156.7 → 159.0 | 14.1% | rule exit |
| 2025-11-14 | 2025-12-11 | 386.3 → 449.0 | 27.5% | rule exit |

### 3. Panic-volume failed breakdown (`panic_reversal`)

Yesterday was a significant down day on a volume spike; today holds above that low and the dislocation score is still negative. Wait one day so you are not catching the falling knife.

Return **28.2%**, CAGR 6.4%, max DD 0.0%, 1 trades, win rate 100%, avg hold 2 sessions. It beat the always-in benchmark on total return.

| Entry | Exit | Spot in → out | Net | Exit |
|---|---|---|---:|---|
| 2025-06-09 | 2025-06-11 | 286.0 → 334.4 | 28.2% | rule exit |

