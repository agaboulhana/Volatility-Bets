"""Checks for the volatility-bet formulas.

These use identities, limits and a second method, not numbers recalled from memory.
"""
from math import exp, log, sqrt
import statistics

import pytest

from pricing import (bs_call, bs_put, implied_vol, realized_vol, straddle_breakevens,
                     straddle_payoff, straddle_pnl, straddle_price)

S, K, R, T = 42.0, 40.0, 0.10, 0.5


# Another method: price at a known sigma, then solve back. Must recover the same sigma.
@pytest.mark.parametrize("sigma", [0.05, 0.20, 0.60, 1.50])
@pytest.mark.parametrize("kind", ["call", "put"])
def test_implied_vol_round_trip(sigma, kind):
    price = (bs_call if kind == "call" else bs_put)(S, K, R, sigma, T)
    assert implied_vol(price, S, K, R, T, kind) == pytest.approx(sigma, abs=1e-6)


# Identity: by put-call parity, a call and a put with the same S, K, r, T have the same implied vol.
def test_call_and_put_give_same_implied_vol():
    c, p = bs_call(S, K, R, 0.3, T), bs_put(S, K, R, 0.3, T)
    assert implied_vol(c, S, K, R, T, "call") == pytest.approx(implied_vol(p, S, K, R, T, "put"), abs=1e-6)


# Failure cases: prices outside no-arbitrage bounds have no implied volatility.
def test_implied_vol_rejects_price_below_intrinsic():
    with pytest.raises(ValueError):
        implied_vol(S - K * exp(-R * T) - 0.01, S, K, R, T, "call")


def test_implied_vol_rejects_price_above_stock():
    with pytest.raises(ValueError):
        implied_vol(S + 1, S, K, R, T, "call")


def test_implied_vol_rejects_bad_kind():
    with pytest.raises(ValueError):
        implied_vol(3.0, S, K, R, T, "straddle")


# Identity: straddle = call + put, and parity gives c + p = 2c - (S - K e^(-rT)).
def test_straddle_price_matches_parity():
    c = bs_call(S, K, R, 0.25, T)
    assert straddle_price(S, K, R, 0.25, T) == pytest.approx(2 * c - (S - K * exp(-R * T)), abs=1e-9)


# Direction: a straddle is long vega, so its price rises with volatility.
def test_straddle_price_rises_with_vol():
    assert straddle_price(S, K, R, 0.30, T) > straddle_price(S, K, R, 0.20, T)


# Payoff at expiry, hand-computed.
@pytest.mark.parametrize("S_T, expected", [(40.0, 0.0), (50.0, 10.0), (30.0, 10.0)])
def test_straddle_payoff_at_expiry(S_T, expected):
    assert straddle_payoff(S_T, 40.0) == expected


# Identity: P&L is zero at both breakevens, and long + short = 0.
def test_breakevens_give_zero_pnl():
    lo, hi = straddle_breakevens(40.0, 5.0, R, T)
    for s in (lo, hi):
        assert straddle_pnl(s, 40.0, 5.0, R, T) == pytest.approx(0.0, abs=1e-12)


def test_long_plus_short_is_zero():
    for s in (25.0, 40.0, 55.0):
        assert straddle_pnl(s, 40.0, 5.0, R, T) + straddle_pnl(s, 40.0, 5.0, R, T, "short") == 0.0


# Hand calculation: worst case for a long straddle is losing the premium, at S_T = K.
def test_max_loss_is_premium_with_zero_rate():
    assert straddle_pnl(40.0, 40.0, 5.0) == -5.0


# Another method: realized vol against Python's statistics.stdev on the same log returns.
def test_realized_vol_matches_statistics_module():
    prices = [100, 101, 99.5, 102, 101.2, 103, 102.4]
    rets = [log(b / a) for a, b in zip(prices[:-1], prices[1:])]
    assert realized_vol(prices) == pytest.approx(statistics.stdev(rets) * sqrt(252), rel=1e-12)


# Limit: prices growing at a constant rate have zero realized volatility.
def test_realized_vol_of_constant_growth_is_zero():
    assert realized_vol([100 * 1.01**i for i in range(10)]) == pytest.approx(0.0, abs=1e-9)


def test_realized_vol_rejects_short_or_bad_series():
    with pytest.raises(ValueError):
        realized_vol([100, 101])
    with pytest.raises(ValueError):
        realized_vol([100, 0, 101])


# --- Strangles ---
from pricing import strangle_breakevens, strangle_payoff, strangle_pnl, strangle_price


# Limit: with equal strikes a strangle is a straddle.
def test_strangle_with_equal_strikes_is_straddle():
    assert strangle_price(S, 40.0, 40.0, R, 0.25, T) == pytest.approx(straddle_price(S, 40.0, R, 0.25, T), abs=1e-12)
    assert strangle_payoff(47.0, 40.0, 40.0) == straddle_payoff(47.0, 40.0)


# Direction: widening the strikes makes the strangle cheaper.
def test_wider_strangle_is_cheaper():
    assert strangle_price(S, 35.0, 45.0, R, 0.25, T) < strangle_price(S, 38.0, 42.0, R, 0.25, T)


# Payoff at expiry, hand-computed for strikes 35 / 45.
@pytest.mark.parametrize("S_T, expected", [(40.0, 0.0), (35.0, 0.0), (45.0, 0.0), (30.0, 5.0), (52.0, 7.0)])
def test_strangle_payoff_at_expiry(S_T, expected):
    assert strangle_payoff(S_T, 35.0, 45.0) == expected


def test_strangle_breakevens_give_zero_pnl():
    lo, hi = strangle_breakevens(35.0, 45.0, 2.0, R, T)
    for s in (lo, hi):
        assert strangle_pnl(s, 35.0, 45.0, 2.0, R, T) == pytest.approx(0.0, abs=1e-12)


def test_strangle_long_plus_short_is_zero():
    for s in (25.0, 40.0, 55.0):
        assert strangle_pnl(s, 35.0, 45.0, 2.0) + strangle_pnl(s, 35.0, 45.0, 2.0, position="short") == 0.0


def test_strangle_rejects_inverted_strikes():
    with pytest.raises(ValueError):
        strangle_price(S, 45.0, 35.0, R, 0.25, T)


# Independent source: Hull, "Options, Futures, and Other Derivatives," 11th ed. (Pearson, 2022),
# Sec. 15.11 Implied Volatilities, p. 336 (US edition; about p. 358 in the Global Edition).
# A call worth 1.875 with S=21, K=20, r=10%, T=0.25 years has implied vol of about 0.235.
def test_implied_vol_matches_hull_example():
    assert implied_vol(1.875, 21, 20, 0.10, 0.25, "call") == pytest.approx(0.235, abs=0.001)


# Critic review 2026-12-07 (commit 75fa312), finding 1: non-finite prices must raise an error, not return nan.
@pytest.mark.parametrize("bad", [float("nan"), float("inf")])
def test_realized_vol_rejects_non_finite_prices(bad):
    with pytest.raises(ValueError):
        realized_vol([100, bad, 101, 102])


# Critic review 2026-12-07 (commit 75fa312), finding 4: extreme rates must raise an error, not overflow.
@pytest.mark.parametrize("bad_r", [-10.0, 5.0])
def test_pricing_rejects_extreme_rates(bad_r):
    with pytest.raises(ValueError):
        bs_call(100, 100, bad_r, 0.2, 1.0)
