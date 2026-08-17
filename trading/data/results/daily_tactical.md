# Backtest (tactical, daily)

Window: 2022-08-09 → 2026-08-17

| Metric | Strategy | TSLA buy&hold | TSLL buy&hold |
|---|---:|---:|---:|
| Total return | 31.9% | 20.3% | -57.7% |
| CAGR | 7.1% |  |  |
| Max drawdown | -10.6% | -65.1% | -82.9% |
| Sharpe (rf=0) | 0.61 |  |  |
| Excess vs TSLA | 11.6% |  |  |

Trades: 3  |  win rate 66.7%  |  avg hold 6.7 bars  |  profit factor 4.21

Notes:
- Fills at next session open after a close signal.
- Stops / take-profits decided on close, filled next open (gap risk included).
- Fee assumption: 10.0 bps per leg.
- Paper/live fills will be worse: no slippage model beyond the fee.

## Trades

| Entry | Exit | Bars | Gross | Net | Exit reason | Entry score |
|---|---|---:|---:|---:|---|---:|
| 2024-04-03 | 2024-04-09 | 4 | 10.5% | 10.3% | mean-revert score=0.59 | -2.74 |
| 2024-04-16 | 2024-04-19 | 3 | -10.2% | -10.4% | stop -14.2% | -2.00 |
| 2025-11-14 | 2025-12-04 | 13 | 33.8% | 33.5% | take-profit 21.6% | -1.81 |
