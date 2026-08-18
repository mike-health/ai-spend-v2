# Aggressive short-hold ranking

Same washout entries, faster vehicles. Window 2022-08-09 → last snapshot.
100% of the sleeve is in the trade so totals are *max-profit*, not a live size.
Short-dated calls use a Black-Scholes / realized-vol mark and a fat options fee.

| Rank | Algorithm | Vehicle | All-in | 25% sleeve | Max DD | Trades | Win | Hold | PF |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 45-day 50-delta call on 1.5σ gap | call | 13757.2% | 515.1% | -64.1% | 32 | 59% | 4.1 | 4.74 |
| 2 | 21-day 50-delta call, 3-day snap, 1.5σ gap | call | 11231.4% | 796.4% | -95.0% | 35 | 57% | 2.9 | 4.37 |
| 3 | 21-day 50-delta call, 5-day hold, 2σ gap | call | 791.3% | 173.1% | -87.0% | 15 | 60% | 3.8 | 3.32 |
| 4 | 21-day 35-delta call, 5-day hold, 2σ gap | call | 539.4% | 199.4% | -92.9% | 15 | 60% | 3.8 | 3.20 |
| 5 | TSLL 5-day sprint on 1.5σ gap | TSLL | 377.0% | 54.0% | -31.9% | 33 | 61% | 3.6 | 3.88 |
| 6 | TSLL 5-day sprint on 2σ gap | TSLL | 104.0% | 22.1% | -26.2% | 15 | 60% | 4.0 | 2.85 |
| 7 | TSLL 5-day sprint on full dislocation | TSLL | -5.4% | -0.8% | -20.5% | 3 | 67% | 4.7 | 0.88 |
| 8 | 7-day 40-delta call, 3-day hold, 2σ gap | call | -18.8% | 266.1% | -99.7% | 15 | 60% | 2.9 | 3.15 |
| 9 | 21-day 50-delta call on full dislocation | call | -53.3% | 16.6% | -87.5% | 3 | 67% | 5.7 | 2.04 |
| 10 | 21-day 50-delta call on quality washout | call | -69.9% | -4.1% | -92.2% | 5 | 60% | 4.4 | 1.00 |
| 11 | 7-day 40-delta call on full dislocation | call | -75.7% | 2.3% | -94.7% | 3 | 67% | 4.3 | 1.40 |

## Three most aggressive books that still made money

### 1. 45-day 50-delta call on 1.5σ gap (`call45_atm_gap15_8d`)

A bit more tenor so theta is slower; still a short hold (8 days).

Return **13757.2%**, max DD -64.1%, 32 trades, win 59%, avg hold 4.1 sessions.

- Vehicle: 45-day ~0.50-delta Tesla call (Black-Scholes mark).
- Take 80% / stop 45% / max hold 8 sessions.
- Fee 75 bps per leg (weeklies are wide). Not a live options tape.
- 100% of the sleeve when in a trade — live size should be a fraction of that.

| Entry | Exit | In → out | Net | Why |
|---|---|---|---:|---|
| 2023-01-12 | 2023-01-24 | 11.95 → 23.13 | 90.7% | take-profit 103.5% |
| 2023-01-26 | 2023-02-03 | 15.50 → 28.49 | 81.0% | take-profit 105.8% |
| 2023-02-06 | 2023-02-17 | 18.50 → 19.99 | 6.4% | time-stop 8 bars |
| 2023-05-30 | 2023-06-07 | 12.21 → 29.06 | 134.3% | take-profit 97.7% |
| 2023-06-08 | 2023-06-12 | 13.30 → 27.42 | 103.0% | take-profit 91.4% |
| 2023-06-13 | 2023-06-21 | 14.64 → 27.90 | 87.7% | take-profit 81.0% |
| 2024-04-01 | 2024-04-08 | 11.01 → 7.45 | -33.4% | stop -49.1% |
| 2024-08-07 | 2024-08-08 | 17.10 → 13.88 | -20.0% | rule exit |
| 2024-08-16 | 2024-08-21 | 17.70 → 21.58 | 20.1% | rule exit |
| 2024-08-23 | 2024-09-06 | 17.36 → 25.47 | 44.6% | time-stop 8 bars |
| 2024-09-24 | 2024-09-25 | 20.04 → 18.66 | -8.3% | rule exit |
| 2024-12-03 | 2024-12-05 | 32.37 → 33.26 | 1.2% | rule exit |
| 2024-12-23 | 2024-12-24 | 38.30 → 40.71 | 4.7% | rule exit |
| 2025-01-02 | 2025-01-08 | 36.71 → 36.84 | -1.1% | rule exit |
| 2025-01-10 | 2025-01-24 | 37.37 → 39.30 | 3.6% | time-stop 8 bars |
| 2025-03-12 | 2025-03-19 | 23.27 → 14.61 | -38.2% | stop -46.7% |
| 2025-03-20 | 2025-03-24 | 21.90 → 37.96 | 70.7% | rule exit |
| 2025-04-28 | 2025-04-29 | 34.84 → 32.56 | -7.9% | rule exit |
| 2025-07-07 | 2025-07-08 | 25.78 → 24.91 | -4.8% | rule exit |
| 2025-07-14 | 2025-07-24 | 24.17 → 15.77 | -35.7% | rule exit |
| 2025-08-07 | 2025-08-12 | 21.45 → 35.15 | 61.4% | rule exit |
| 2025-11-19 | 2025-12-03 | 27.99 → 38.59 | 35.8% | time-stop 8 bars |
| 2025-12-04 | 2025-12-16 | 30.18 → 35.25 | 15.0% | rule exit |
| 2026-01-22 | 2026-01-27 | 23.68 → 23.70 | -1.4% | rule exit |
| 2026-04-06 | 2026-04-09 | 18.97 → 10.07 | -47.7% | rule exit |
| 2026-04-13 | 2026-04-16 | 18.29 → 48.80 | 162.9% | take-profit 161.5% |
| 2026-04-24 | 2026-04-27 | 21.86 → 20.65 | -7.0% | rule exit |
| 2026-05-04 | 2026-05-07 | 21.07 → 29.64 | 38.6% | rule exit |
| 2026-06-26 | 2026-06-30 | 23.19 → 46.31 | 96.7% | take-profit 121.2% |
| 2026-07-06 | 2026-07-14 | 29.83 → 25.60 | -15.5% | rule exit |
| 2026-08-04 | 2026-08-05 | 23.61 → 22.83 | -4.7% | rule exit |
| 2026-08-06 | 2026-08-07 | 22.57 → 25.30 | 10.4% | rule exit |

### 2. 21-day 50-delta call, 3-day snap, 1.5σ gap (`call21_atm_gap15_3d`)

More signals, faster exit. Designed to grab the 3–5 day bounce the event study found.

Return **11231.4%**, max DD -95.0%, 35 trades, win 57%, avg hold 2.9 sessions.

- Vehicle: 21-day ~0.50-delta Tesla call (Black-Scholes mark).
- Take 80% / stop 45% / max hold 3 sessions.
- Fee 100 bps per leg (weeklies are wide). Not a live options tape.
- 100% of the sleeve when in a trade — live size should be a fraction of that.

| Entry | Exit | In → out | Net | Why |
|---|---|---|---:|---|
| 2023-01-12 | 2023-01-19 | 8.60 → 10.25 | 16.9% | time-stop 3 bars |
| 2023-01-23 | 2023-01-27 | 9.84 → 26.71 | 166.0% | take-profit 151.7% |
| 2023-01-30 | 2023-02-03 | 13.20 → 13.85 | 2.8% | time-stop 3 bars |
| 2023-02-06 | 2023-02-10 | 13.30 → 16.69 | 23.0% | time-stop 3 bars |
| 2023-05-30 | 2023-06-05 | 8.61 → 18.91 | 115.2% | take-profit 91.0% |
| 2023-06-06 | 2023-06-09 | 9.03 → 32.63 | 254.0% | take-profit 128.6% |
| 2023-06-12 | 2023-06-16 | 10.17 → 15.08 | 45.4% | time-stop 3 bars |
| 2024-04-01 | 2024-04-03 | 7.77 → 2.57 | -67.5% | stop -54.6% |
| 2024-08-07 | 2024-08-08 | 12.22 → 9.14 | -26.7% | rule exit |
| 2024-08-16 | 2024-08-21 | 12.64 → 17.02 | 32.0% | rule exit |
| 2024-08-23 | 2024-08-29 | 12.37 → 8.22 | -34.8% | time-stop 3 bars |
| 2024-09-24 | 2024-09-25 | 14.27 → 12.89 | -11.5% | rule exit |
| 2024-12-03 | 2024-12-05 | 23.21 → 24.55 | 3.7% | rule exit |
| 2024-12-23 | 2024-12-24 | 27.42 → 29.47 | 5.3% | rule exit |
| 2025-01-02 | 2025-01-08 | 26.36 → 25.23 | -6.2% | time-stop 3 bars |
| 2025-01-10 | 2025-01-16 | 26.85 → 42.71 | 55.9% | time-stop 3 bars |
| 2025-01-22 | 2025-01-28 | 27.61 → 12.69 | -54.9% | stop -51.4% |
| 2025-03-12 | 2025-03-18 | 16.71 → 7.00 | -58.9% | time-stop 3 bars |
| 2025-03-20 | 2025-03-24 | 15.73 → 31.39 | 95.6% | rule exit |
| 2025-04-28 | 2025-04-29 | 25.41 → 22.94 | -11.5% | rule exit |
| 2025-07-07 | 2025-07-08 | 18.46 → 18.58 | -1.3% | rule exit |
| 2025-07-14 | 2025-07-18 | 17.18 → 16.78 | -4.3% | time-stop 3 bars |
| 2025-08-07 | 2025-08-12 | 15.17 → 29.49 | 90.5% | rule exit |
| 2025-11-19 | 2025-11-25 | 19.82 → 22.33 | 10.4% | time-stop 3 bars |
| 2025-11-28 | 2025-12-04 | 20.99 → 31.41 | 46.6% | time-stop 3 bars |
| 2025-12-05 | 2025-12-11 | 20.78 → 15.69 | -26.0% | time-stop 3 bars |
| 2026-01-22 | 2026-01-27 | 16.64 → 16.28 | -4.1% | rule exit |
| 2026-04-06 | 2026-04-08 | 13.32 → 13.30 | -2.1% | stop -52.1% |
| 2026-04-13 | 2026-04-16 | 12.83 → 44.66 | 241.1% | take-profit 238.4% |
| 2026-04-24 | 2026-04-27 | 15.39 → 14.13 | -10.1% | rule exit |
| 2026-05-04 | 2026-05-07 | 14.80 → 23.56 | 56.0% | rule exit |
| 2026-06-26 | 2026-06-30 | 16.37 → 40.04 | 139.8% | take-profit 177.1% |
| 2026-07-06 | 2026-07-10 | 21.19 → 24.77 | 14.5% | time-stop 3 bars |
| 2026-08-04 | 2026-08-05 | 16.75 → 15.89 | -7.0% | rule exit |
| 2026-08-06 | 2026-08-07 | 16.00 → 18.54 | 13.5% | rule exit |

### 3. 21-day 50-delta call, 5-day hold, 2σ gap (`call21_atm_gap2_5d`)

ATM-ish weekly/monthly call on the 2σ TSLL gap; exit in 5 days or +100%.

Return **791.3%**, max DD -87.0%, 15 trades, win 60%, avg hold 3.8 sessions.

- Vehicle: 21-day ~0.50-delta Tesla call (Black-Scholes mark).
- Take 100% / stop 50% / max hold 5 sessions.
- Fee 100 bps per leg (weeklies are wide). Not a live options tape.
- 100% of the sleeve when in a trade — live size should be a fraction of that.

| Entry | Exit | In → out | Net | Why |
|---|---|---|---:|---|
| 2023-01-30 | 2023-02-07 | 13.20 → 20.63 | 53.1% | time-stop 5 bars |
| 2023-05-31 | 2023-06-06 | 8.56 → 17.89 | 104.8% | take-profit 124.5% |
| 2023-06-12 | 2023-06-21 | 10.17 → 27.79 | 167.9% | take-profit 165.3% |
| 2024-08-07 | 2024-08-08 | 12.22 → 9.14 | -26.7% | rule exit |
| 2025-01-06 | 2025-01-08 | 29.50 → 14.72 | -51.1% | rule exit |
| 2025-01-10 | 2025-01-21 | 26.85 → 46.33 | 69.1% | time-stop 5 bars |
| 2025-01-22 | 2025-01-28 | 27.61 → 12.69 | -54.9% | stop -51.4% |
| 2025-03-17 | 2025-03-19 | 16.38 → 9.76 | -41.6% | stop -51.9% |
| 2025-04-28 | 2025-04-29 | 25.41 → 22.94 | -11.5% | rule exit |
| 2025-08-07 | 2025-08-12 | 15.17 → 29.49 | 90.5% | rule exit |
| 2025-11-21 | 2025-12-02 | 19.53 → 33.33 | 67.3% | time-stop 5 bars |
| 2025-12-05 | 2025-12-15 | 20.78 → 24.56 | 15.8% | time-stop 5 bars |
| 2026-05-04 | 2026-05-07 | 14.80 → 23.56 | 56.0% | rule exit |
| 2026-06-29 | 2026-06-30 | 18.55 → 32.02 | 69.2% | rule exit |
| 2026-07-06 | 2026-07-14 | 21.19 → 16.67 | -22.9% | time-stop 5 bars |

