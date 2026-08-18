# Backtest log (TSLA / TSLL, through 2026-08-17)

In-sample results on split-adjusted daily Yahoo bars. **Three to seven trades
is not a finished strategy.** Treat this as a starting algorithm and a
sanity check that the dislocation idea is not immediately false.

## Default overlay (hold TSLA, swap to TSLL on signal)

Window: 2022-08-09 → 2026-08-17. Fees 10 bps/leg. Next-open fills.

| Book | Total return | Max drawdown |
|---|---:|---:|
| Overlay (default, PA confirm on) | **+35.2%** | −65.1% |
| TSLA buy & hold | +20.3% | −65.1% |
| TSLL buy & hold | **−57.7%** | −82.9% |
| Overlay without PA confirm | +50.6% | −65.1% |
| Tactical cash↔TSLL (PA on) | +31.9% | **−10.6%** |

Default overlay trades (n=3, 2 wins):

| Entry | Exit | Net | Why it fired |
|---|---|---:|---|
| 2024-04-03 | 2024-04-09 | +10.3% | Post-delivery washout; TSLL lagged 2× Tesla |
| 2024-04-16 | 2024-04-19 | −10.4% | Second dip; stopped as Tesla kept falling |
| 2025-11-14 | 2025-12-04 | +33.5% | Significant TSLL down bar, then a multi-week rebound |

## What this supports

1. **Do not hold TSLL for the 2–3 year thesis.** Over this window it lost 58%
   while Tesla gained 20%. Daily-reset leverage decay is real.
2. **The sleeve can add return on top of Tesla** when you only own TSLL for a
   few days after an unusual relative washout.
3. **Overlay drawdown equals Tesla drawdown** because you still sit in TSLA
   between signals. Tactical mode isolates the sleeve (shallow DD, idle cash).
4. **Today (2026-08-17) is not an entry.** Daily score +0.36, weekly −0.21.

## What this does not support

- Weekly overlay printed +47% on **one** trade (the 2024-04-22 Tesla squeeze
  week). That is a sample of one, not a weekly system.
- Sensitivity prefers `entry_z=-2.0` and `gap_window=5` in-sample. That is
  overfitting until it is walk-forwarded.
- No slippage, no borrow, no taxes. Live will be worse than paper.
- SpaceX is still unlisted. RKLB is tandem only.

## Next measurements

1. Tag the three default trades (and the four extra no-PA trades) as news vs
   mechanics vs tandem dump.
2. Paper the next live signal at small size before changing weights.
3. Add earnings / delivery / options-expiry flags so we can see which
   washouts actually mean-revert.
