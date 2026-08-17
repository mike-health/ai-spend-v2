# Backtest (overlay, weekly)

Window: 2022-08-12 → 2026-08-14

| Metric | Strategy | TSLA buy&hold | TSLL buy&hold |
|---|---:|---:|---:|
| Total return | 48.0% | 14.1% | -60.6% |
| CAGR | 10.3% |  |  |
| Max drawdown | -62.7% | -62.7% | -79.1% |
| Sharpe (rf=0) | 0.45 |  |  |
| Excess vs TSLA | 33.9% |  |  |

Trades: 1  |  win rate 100.0%  |  avg hold 1.0 bars  |  profit factor inf

Notes:
- Fills at next session open after a close signal.
- Stops / take-profits decided on close, filled next open (gap risk included).
- Fee assumption: 10.0 bps per leg (two legs on each overlay switch).
- Paper/live fills will be worse: no slippage model beyond the fee.

## Trades

| Entry | Exit | Bars | Gross | Net | Exit reason | Entry score |
|---|---|---:|---:|---:|---|---:|
| 2024-04-26 | 2024-05-03 | 1 | 74.6% | 74.3% | take-profit 28.4% | -2.06 |
