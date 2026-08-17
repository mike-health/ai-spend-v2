from __future__ import annotations

from tesla_dislocation.options import bs_call, bs_call_delta, strike_for_delta


def test_atm_call_is_positive_and_below_spot():
    premium = bs_call(100.0, 100.0, 1.5, 0.045, 0.50)
    assert 5.0 < premium < 100.0


def test_expired_itm_call_is_intrinsic():
    assert abs(bs_call(120.0, 100.0, 0.0, 0.045, 0.50) - 20.0) < 1e-9


def test_strike_for_delta_near_target():
    spot, tenor, rate, sigma = 200.0, 1.5, 0.045, 0.55
    strike = strike_for_delta(spot, tenor, rate, sigma, 0.70)
    delta = bs_call_delta(spot, strike, tenor, rate, sigma)
    assert abs(delta - 0.70) < 0.02
