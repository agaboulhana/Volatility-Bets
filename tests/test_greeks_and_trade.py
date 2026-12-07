"""Checks for straddle vega and theta, the trade suggestion, and the sample data file.

Independent benchmarks:
- Hull, Options, Futures, and Other Derivatives (11th ed.), Greek Letters chapter, worked example:
  S0 = 49, K = 50, r = 5%, sigma = 20%, T = 20 weeks (0.3846 years)
  -> call vega = 12.1 per 1.00 change in sigma, call theta = -4.31 per year.
  A put with the same strike has the same vega, and by put-call parity
  put theta = call theta + r K e^(-rT). So straddle vega = 2 x 12.1 and
  straddle theta = 2 x (-4.31) + r K e^(-rT).
- Finite differences: vega is the slope of the straddle price in sigma, and theta is minus the
  slope in time to expiry. These reprice with straddle_price, a different calculation from the
  closed-form Greeks.
Tolerances: 0.05 for Hull's figures because Hull rounds to 12.1 and -4.31; 1e-4 for finite
differences (step 1e-5). These tests cannot show that Black-Scholes is the right model.
"""
import csv
from math import exp
from pathlib import Path

import pytest

from pricing import realized_vol, straddle_price, straddle_theta, straddle_vega, suggest_trade

S, K, R, SIGMA, T = 49.0, 50.0, 0.05, 0.20, 0.3846
H = 1e-5


def test_straddle_vega_matches_hull_example():
    assert straddle_vega(S, K, R, SIGMA, T) == pytest.approx(2 * 12.1, abs=0.05)


def test_straddle_theta_matches_hull_example_and_parity():
    expected = 2 * (-4.31) + R * K * exp(-R * T)
    assert straddle_theta(S, K, R, SIGMA, T) == pytest.approx(expected, abs=0.05)


@pytest.mark.parametrize("sigma", [0.1, 0.25, 0.6])
@pytest.mark.parametrize("strike", [40.0, 50.0, 60.0])
def test_vega_equals_price_slope_in_sigma(sigma, strike):
    slope = (straddle_price(S, strike, R, sigma + H, T) - straddle_price(S, strike, R, sigma - H, T)) / (2 * H)
    assert straddle_vega(S, strike, R, sigma, T) == pytest.approx(slope, abs=1e-4)


@pytest.mark.parametrize("sigma", [0.1, 0.25, 0.6])
@pytest.mark.parametrize("strike", [40.0, 50.0, 60.0])
def test_theta_equals_minus_price_slope_in_time(sigma, strike):
    slope = (straddle_price(S, strike, R, sigma, T + H) - straddle_price(S, strike, R, sigma, T - H)) / (2 * H)
    assert straddle_theta(S, strike, R, sigma, T) == pytest.approx(-slope, abs=1e-4)


def test_atm_straddle_has_positive_vega_and_negative_theta():
    assert straddle_vega(100, 100, 0.04, 0.25, 30 / 365) > 0
    assert straddle_theta(100, 100, 0.04, 0.25, 30 / 365) < 0


def test_greeks_reject_bad_inputs():
    with pytest.raises(ValueError):
        straddle_vega(S, K, R, 0.0, T)
    with pytest.raises(ValueError):
        straddle_theta(S, K, R, SIGMA, 0.0)


@pytest.mark.parametrize("iv, rv, expected", [
    (0.20, 0.25, "long"),     # realized well above implied: options look cheap
    (0.25, 0.20, "short"),    # realized well below implied: options look expensive
    (0.20, 0.205, "none"),    # half a vol point apart: inside the 1-point band
    (0.20, 0.20, "none"),     # equal: no edge (the old app said "sell" here)
    (0.20, 0.189, "short"),   # just over 1 vol point below
    (0.20, 0.211, "long"),    # just over 1 vol point above
])
def test_suggest_trade(iv, rv, expected):
    assert suggest_trade(iv, rv, band=0.01) == expected


def test_suggest_trade_zero_band_and_bad_band():
    assert suggest_trade(0.20, 0.2001, band=0.0) == "long"
    with pytest.raises(ValueError):
        suggest_trade(0.20, 0.25, band=-0.01)


def test_sample_data_file_is_usable():
    path = Path(__file__).parent.parent / "data" / "sample_closes_synthetic.csv"
    with path.open() as f:
        rows = list(csv.DictReader(f))
    dates = [r["Date"] for r in rows]
    closes = [float(r["Close"]) for r in rows]
    assert len(closes) - 1 >= 20            # enough returns that the app does not warn
    assert dates == sorted(dates)           # oldest first, as the app expects
    assert all(p > 0 for p in closes)
    # Generated with 25% volatility; 60 returns give a sampling error of roughly 25%/sqrt(120) = 2.3 points.
    assert realized_vol(closes) == pytest.approx(0.25, abs=0.05)
