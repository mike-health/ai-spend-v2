# Three LEAPS entry algorithms (Tesla, 2022-08-09 → 2026-08-17)

Instrument in every test: an **18-month ~0.70-delta Tesla call**, marked with
Black-Scholes and a realized-vol IV proxy. This is **not** a live options
tape. Spreads, the real IV surface, and pin risk are missing. Use the ranking
to choose *when* to buy a long-dated call, not as a P&L forecast.

Always holding that call and rolling it lost **72.5%** (max drawdown −94%).
Tesla’s path and vol from late 2022 through 2026 punished untimed LEAPS.
Timing was the whole game.

## What the historical review showed

Forward returns after each setup (overlapping events; average session in
parentheses: +1.9% Tesla / +5.2% modeled LEAPS over 20 days).

| Setup | n | 20d Tesla | 20d hit | 60d Tesla | 20d LEAPS | 60d LEAPS |
|---|---:|---:|---:|---:|---:|---:|
| Full dislocation (score ≤ −1.75 + down bar) | 4 | **+10.1%** | **100%** | **+28.6%** | **+41%** | **+76%** |
| Quality washout (score or RSI, vol not rich) | 11 | +10.8% | 82% | −2.4% | +20% | −22% |
| TSLL 2× path ≥ 2σ cheap | 20 | +4.6% | 65% | **−3.4%** | +3% | −13% |
| Post-earnings (days 1–5) | 48 | +3.7% | 64% | +8.2% | +2% | +11% |
| Delivery window (first week Jan/Apr/Jul/Oct) | 81 | −0.7% | 46% | +11.1% | 0% | +24% |
| Tandem 5-day dump (QQQ/ARKK/RKLB) | 62 | **−2.9%** | **27%** | −0.9% | −1% | +4% |
| Cheap-vol dip below 50-day | 17 | −1.5% | 41% | −5.3% | +7% | −7% |
| Any Tesla significant down day | 67 | 0.0% | 53% | +4.9% | +6% | +15% |

Read that table as: **do not buy every dip, every earnings, or every sector
flush.** The only setups that were both cheap *and* mean-reverting were the
derivative dislocations. The 2× path gap works if you **exit within about two
weeks**. Holding that same gap for 60 days gave the edge back.

Calendar rules (delivery, opex) look fine as overlapping averages and **lose
money** as a standalone always-on system. Tandem dumps are a trap.

## The three most profitable timed algorithms

Ranked by modeled sleeve return. Cash when flat. Next-open fills. 50 bps
options fee each way.

### 1. `leverage_gap_only` — 2× path gap (+117%, 12 trades)

**Rule.** Buy the LEAPS when TSLL’s 10-day compounded path is at least **2σ
cheap** versus a perfect daily-reset 2× Tesla path, and it is not inside
three days of earnings. Sell when that z-score is back to 0, or +80% / −40%
on the call, or 45 sessions.

**Why it won.** TSLL often overshoots Tesla to the downside on mechanical
rebalancing and tandem selling. That gap closed in a week on average (mean
hold 7 sessions). Event study agrees: +4.0% Tesla over 5 days, gone by day 60.

**Sample.** 12 trades, 50% wins, profit factor 3.03, max DD −44%. One +102%
winner (May–June 2023) does a lot of the work; without it the book is still
positive but ordinary.

### 2. `dislocation_leaps` — full composite + down bar (+69%, 3 trades)

**Rule.** Buy when the composite dislocation score is **≤ −1.75**, TSLL
printed a **significant down bar**, and earnings are more than three days
away. Sell when the score reverts to 0, or +80% / −40%, or 60 sessions.

Score = 0.35 leverage-gap z + 0.25 log-residual z + 0.20 relative-potential z
+ 0.20 tandem residual z.

**Why it is #2.** Highest *quality* setup in the event study (4 events, 100%
20-day hit, +28.6% Tesla / +76% LEAPS over 60 days). The backtest took three
of those and won all three (+16%, +14%, +28%). Sample is thin. Treat it as
the **high-conviction** filter, not a frequent system.

### 3. `panic_reversal` — failed breakdown after a volume panic (+28%, 1 trade)

**Rule.** Yesterday was a significant Tesla down day on a volume spike.
Today holds above yesterday’s low, and the dislocation score is still
negative. Sell on score revert, +80% / −40%, or 40 sessions.

**Why it is #3 by P&L, not by trust.** One trade (2025-06-09 → 2025-06-11,
+28%). The event study’s single case even has a negative modeled 20-day
LEAPS return if you mark through the next month. **Do not size this as a
standalone system.** Keep it as a confirmation flag on top of #1 or #2.

## What to paper next

1. Run `python -m tesla_dislocation leaps` after each refresh.
2. Paper **#1** at small size (it is the only rule with a double-digit trade
   count). Use **#2** as a “size up” overlay when both fire.
3. Do not buy tandem flushes, cheap-vol 50-day dips, or a standing always-in
   LEAPS book on this evidence.
4. The long-term (2–3 year) Tesla thesis is the *reason* the call is a call.
   The edge is still a **short hold after a derivative washout**. Marrying
   the LEAPS for years is what the −72% baseline did.

## Today (2026-08-17)

Tesla ~$341, TSLL ~$8.69, composite score **+0.36**, leverage-gap z **+0.59**,
RSI 48, below the 200-day. **None of the three rules fires.**

Re-check with:

```bash
cd trading
python -m tesla_dislocation leaps
python -m tesla_dislocation scan
```
