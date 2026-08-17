# Aggressive short-hold volatility book

The LEAPS study bought 18-month calls and held about a week. This pass uses
the **same washout** (TSLL cheap versus a 2× Tesla path) but faster vehicles:
TSLL itself, and 7- to 45-day Tesla calls. Holds are 3–8 sessions.

Window: 2022-08-09 → 2026-08-17. Next-open fills. Call marks are Black-Scholes
with a realized-vol IV proxy and a fat options fee (75–150 bps). **Not a live
options tape.**

All-in means 100% of the sleeve in each trade. That is how you get the huge
percentages — and the −87% to −95% drawdowns. The 25% sleeve column compounds
the same trades using a quarter of equity each time.

## Ranking

| Rank | Algorithm | All-in | 25% sleeve | Max DD | Trades | Win | Hold |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | 45-day 50Δ call on 1.5σ gap | **+13,757%** | **+515%** | −64% | 32 | 59% | 4.1d |
| 2 | 21-day 50Δ call, 3-day snap, 1.5σ gap | +11,231% | **+796%** | −95% | 35 | 57% | 2.9d |
| 3 | 21-day 50Δ call, 5-day hold, 2σ gap | +791% | +173% | −87% | 15 | 60% | 3.8d |
| 4 | 21-day 35Δ call, 5-day hold, 2σ gap | +539% | +199% | −93% | 15 | 60% | 3.8d |
| 5 | **TSLL 5-day sprint on 1.5σ gap** | +377% | +54% | **−32%** | 33 | 61% | 3.6d |
| 6 | TSLL 5-day sprint on 2σ gap | +104% | +22% | −26% | 15 | 60% | 4.0d |
| 8 | 7-day 40Δ call on 2σ gap | −19% | +266% | **−99.7%** | 15 | 60% | 2.9d |

7-day weeklies have a fine trade-level profit factor (3.15) and still **ruin
an all-in book**. Theta plus one bad cluster is enough. Do not use weeklies
as the whole account.

## Three books to paper (greater profit, short holds)

### 1. `call45_atm_gap15_8d` — 45-day 50-delta call on a 1.5σ TSLL gap

**Rule.** When TSLL’s 10-day 2× path is ≥ 1.5σ cheap and earnings are more
than three days away, buy a ~45-day 50-delta Tesla call. Sell on gap
mean-revert, +80%, −45%, or 8 sessions.

**Why it is #1.** Slightly easier trigger than 2σ (32 trades vs 15) and
enough tenor that a 4-day bounce is not eaten by theta. Average hold 4.1
days. 25% sleeve still **+515%** over the window.

**Live size.** 10–25% of the trading sleeve per signal. All-in drawdown was
−64%.

### 2. `call21_atm_gap15_3d` — 21-day 50-delta, out in 3 days

**Rule.** Same 1.5σ gap. Buy a ~21-day 50-delta call. Hard exit at 3
sessions, +80%, or −45%.

**Why it is #2.** This is the event-study 3–5 day bounce, expressed as
gamma. 35 trades, 57% wins, several +100–250% option marks (Jan 2023, Jun
2023, Apr 2026). 25% sleeve **+796%** — the best fractional book — but
all-in drawdown was **−95%**. Only usable if you cap size.

### 3. `tsll_gap15_5d` — TSLL 5-day sprint (the livable aggressive book)

**Rule.** Same 1.5σ gap. Buy TSLL, sell on gap revert, +20%, −10%, or 5
sessions.

**Why it is the one to start with.** +377% all-in, **−32% drawdown**, 33
trades, 61% wins, no options-model fiction. You give up the 10× call
fantasy and keep a book you can actually sit through. If you want more
torque later, overlay #1 at 10–15% of equity on the same signal.

## What not to do

- **7-day OTM calls, all-in.** Trade expectancy can be positive and the
  account still goes to zero.
- **Full-dislocation-only short calls.** Only 3 signals; one stop wipes the
  compounding.
- **Marrying the call.** The edge is a 3–8 day bounce after the gap. That
  is the opposite of the −72% always-in LEAPS book.

## Today (2026-08-17)

Leverage-gap z is **+0.59**. No 1.5σ or 2σ gap. **No aggressive entry.**

```bash
cd trading
python -m tesla_dislocation aggressive
python -m tesla_dislocation scan
```
