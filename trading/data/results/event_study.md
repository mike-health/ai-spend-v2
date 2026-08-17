# Tesla setup event study

Forward returns after the close of each setup session. Overlapping
events are kept. LEAPS column is a modeled 18-month 0.70-delta call.

| Setup | n | 5d TSLA | 20d TSLA | 60d TSLA | 20d hit | 20d LEAPS | 60d LEAPS |
|---|---:|---:|---:|---:|---:|---:|---:|
| all_sessions | 1009 | 0.4% | 1.9% | 6.5% | 48% | 5.2% | 16.1% |
| tsla_sig_down | 67 | 0.5% | 0.0% | 4.9% | 53% | 5.5% | 14.7% |
| tsll_sig_down | 69 | 0.6% | 0.2% | 5.4% | 54% | 6.2% | 16.3% |
| dislocation_entry | 4 | -1.0% | 10.1% | 28.6% | 100% | 41.0% | 76.2% |
| leverage_gap_2s | 20 | 4.0% | 4.6% | -3.4% | 65% | 2.9% | -13.1% |
| rsi_oversold_uptrend | 0 | nan% | nan% | nan% | nan% | nan% | nan% |
| cheap_vol_dip | 17 | 0.0% | -1.5% | -5.3% | 41% | 7.2% | -6.6% |
| tandem_5d_dump | 62 | -0.9% | -2.9% | -0.9% | 27% | -0.8% | 3.8% |
| panic_reversal | 1 | 10.2% | 0.9% | 13.2% | 100% | -19.7% | -24.1% |
| post_earnings_1_5d | 48 | 0.9% | 3.7% | 8.2% | 64% | 1.5% | 11.4% |
| pre_earnings_3d | 29 | -0.5% | 2.2% | 7.7% | 32% | 9.3% | 23.3% |
| delivery_window | 81 | -0.4% | -0.7% | 11.1% | 46% | 0.4% | 24.1% |
| opex | 46 | 0.6% | 2.8% | 7.8% | 48% | 9.1% | 23.5% |
| quality_washout | 11 | 3.0% | 10.8% | -2.4% | 82% | 19.8% | -22.2% |
