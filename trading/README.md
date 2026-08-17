# Tesla / SpaceX derivative dislocation model

First testable algorithm for buying leveraged Tesla products when they are
unusually cheap versus Tesla itself, their own trend, and the risk-on names
that usually move with them.

This is research code. It does not place live orders. Paper trading on Kraken
can only cover a Tesla xStock if one is listed — **TSLL is a US brokerage ETF**.

## Thesis

You are willing to own Tesla (and SpaceX when it is tradable) for 2–3 years.
Leveraged derivatives such as TSLL are **not** the long-term vehicle. Daily-reset
2x products lose to a simple 2× Tesla hold whenever volatility is high. The
edge this model looks for is shorter:

> After a mechanical or news-driven washout, TSLL often drops more than 2×
> Tesla, more than its own trend, and more than a tandem basket (QQQ / ARKK /
> RKLB) would imply. That extra cheapness has historically mean-reverted over
> days to a few weeks.

SpaceX is still private. RKLB is the public space tandem proxy until a SpaceX
listing or tokenized share exists. Add it to `UniverseConfig.underlying` then.

## What “potential” means here

The model does not forecast a 2–3 year target. It measures four gaps, each
expressed as a rolling z-score (negative = cheap):

| Feature | Question it answers |
|---|---|
| Leverage gap | Did TSLL lag a perfect daily-reset 2× Tesla path over the last N days? |
| Log residual | Is `log(TSLL)` cheap versus a rolling regression on `log(TSLA)`? |
| Relative potential | Did TSLL lose more versus its EMA than TSLA lost versus its EMA? |
| Tandem residual | After controlling for Tesla and QQQ/ARKK/RKLB, was today’s TSLL return still an overshoot lower? |

Composite score (default weights 0.35 / 0.25 / 0.20 / 0.20):

```
score = 0.35 z_leverage + 0.25 z_log + 0.20 z_potential + 0.20 z_tandem
```

Significant daily or weekly price action (return beyond 1.5σ, wide range,
volume spike) is computed on every bar and used as **entry confirmation**.

## Default algorithm

1. Hold TSLA (overlay mode). Cash↔TSLL is available as `--tactical`.
2. At the close, compute the composite score.
3. **Enter TSLL next open** when `score <= -1.75` and TSLL printed a significant down bar.
4. **Exit next open** on the first of: score back to 0, +18% take-profit, −12% stop, or 15 trading days.
5. Fees: 10 bps per leg (20 bps on each overlay switch). Kraken-style 26 bps is a CLI flag.

Weekly mode (`--weekly`) uses Friday bars, a 4-week gap window, and a 6-week time stop.

## LEAPS entry research

Long-dated Tesla calls are a different vehicle from TSLL. The same washout
features were tested as **18-month ~0.70-delta call** entries. Always-in
rolled LEAPS lost 72.5% over 2022–2026. The three timed rules that made
money, and the setups that did not, are in
[`data/results/LEAPS_TOP3.md`](data/results/LEAPS_TOP3.md).

```bash
python -m tesla_dislocation leaps
python -m tesla_dislocation aggressive   # short-dated calls + TSLL sprints
```

Aggressive short-hold ranking (45-day 50Δ calls and TSLL 5-day sprints on
the same 1.5σ gap): [`data/results/AGGRESSIVE.md`](data/results/AGGRESSIVE.md).

## Commands

```bash
cd trading
pip install -r requirements.txt

# Download prices (cached under data/cache) and backtest
python -m tesla_dislocation backtest --refresh --out data/results/daily_overlay.md
python -m tesla_dislocation backtest --weekly --out data/results/weekly_overlay.md
python -m tesla_dislocation backtest --tactical --out data/results/daily_tactical.md

# Is there a setup today?
python -m tesla_dislocation scan
python -m tesla_dislocation scan --weekly --paper

# Parameter grid
python -m tesla_dislocation sensitivity --out data/results/sensitivity.json

pytest
```

## First backtest (through 2026-08-17)

Full write-up: [`data/results/SUMMARY.md`](data/results/SUMMARY.md).

Default overlay (TSLA core, TSLL only on dislocation, next-open, 10 bps/leg):

- Overlay **+35.2%** vs TSLA **+20.3%** vs TSLL buy-and-hold **−57.7%**
- 3 trades, 2 wins, average hold 6.7 days
- Overlay drawdown matches Tesla (−65%). The tactical cash↔TSLL sleeve
  made +31.9% with a −10.6% drawdown.
- **No entry on 2026-08-17** (daily score +0.36)

This is in-sample and thin. It is enough to start iterating, not enough to
trade large.

## How to improve it

The first version is intentionally simple so each change is measurable.

1. **Label the drivers.** Tag historical entries as mechanics (options expiry,
   TSLL rebalance), Tesla-specific news, or tandem sector dumps. Keep the
   ones that actually mean-reverted.
2. **Add a news / event flag** (earnings, delivery prints, index rebalance).
   The current model is price-only.
3. **Options.** When you have IV and put-skew history, treat a vol crush or
   dealer-hedge washout as a second confirmation.
4. **SpaceX.** On listing, add the cash equity as a second underlying and
   any leveraged product as a second derivative pair. Do not proxy SpaceX
   with RKLB for the *entry asset* — RKLB is tandem only.
5. **Walk-forward.** Re-estimate weights on a rolling 2-year window; freeze
   them for the next 6 months. The committed backtest is in-sample.
6. **Do not promote to live** until several paper or small-lot live sessions
   are stable after fees and slippage. Kraken paper fills at the quote with
   a 0.26% taker fee and **no slippage model**.

## Safety

- Long-only, one position, hard stop and time stop.
- No live Kraken orders from this package.
- Buy-and-hold TSLL over the same window is the honesty check: if the
  overlay cannot beat TSLA after fees, do not trade it.
