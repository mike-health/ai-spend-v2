# Backtest (overlay, daily)

Window: 2022-08-09 → 2026-08-17

| Metric | Strategy | TSLA buy&hold | TSLL buy&hold |
|---|---:|---:|---:|
| Total return | 50.6% | 20.3% | -57.7% |
| CAGR | 10.7% |  |  |
| Max drawdown | -65.1% | -65.1% | -82.9% |
| Sharpe (rf=0) | 0.47 |  |  |
| Excess vs TSLA | 30.3% |  |  |

Trades: 7  |  win rate 71.4%  |  avg hold 5.4 bars  |  profit factor 5.08

Notes:
- Fills at next session open after a close signal.
- Stops / take-profits decided on close, filled next open (gap risk included).
- Fee assumption: 10.0 bps per leg (two legs on each overlay switch).
- Paper/live fills will be worse: no slippage model beyond the fee.

## Trades

| Entry | Exit | Bars | Gross | Net | Exit reason | Entry score |
|---|---|---:|---:|---:|---|---:|
| 2024-04-03 | 2024-04-09 | 4 | 10.5% | 10.3% | mean-revert score=0.59 | -2.74 |
| 2024-04-16 | 2024-04-19 | 3 | -10.2% | -10.4% | stop -14.2% | -2.00 |
| 2024-04-23 | 2024-04-25 | 2 | 21.2% | 21.0% | take-profit 28.3% | -1.79 |
| 2024-08-07 | 2024-08-08 | 1 | -5.2% | -5.3% | mean-revert score=0.13 | -2.01 |
| 2025-01-10 | 2025-01-31 | 14 | 3.4% | 3.2% | mean-revert score=0.06 | -1.77 |
| 2025-11-14 | 2025-12-04 | 13 | 33.8% | 33.5% | take-profit 21.6% | -1.81 |
| 2026-06-29 | 2026-06-30 | 1 | 12.3% | 12.1% | mean-revert score=0.99 | -1.77 |
