"""Pricing formulas for the app.

Keep this file free of Streamlit code so every function can be tested with pytest.
Units: S and K in index points or dollars, r and sigma as decimals per year
(0.05, not 5), T in years.
"""
from math import erf, exp, isfinite, log, pi, sqrt


def norm_cdf(x: float) -> float:
    """Standard normal cumulative distribution function N(x)."""
    return 0.5 * (1.0 + erf(x / sqrt(2.0)))


def bs_d1_d2(S: float, K: float, r: float, sigma: float, T: float) -> tuple[float, float]:
    """Black-Scholes-Merton d1 and d2 (no dividends)."""
    if S <= 0 or K <= 0 or sigma <= 0 or T <= 0:
        raise ValueError("S, K, sigma and T must be positive")
    if not -1 < r < 1:
        raise ValueError("r must be between -100% and 100% per year (as a decimal, -1 to 1)")
    d1 = (log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * sqrt(T))
    return d1, d1 - sigma * sqrt(T)


def bs_call(S: float, K: float, r: float, sigma: float, T: float) -> float:
    """European call price under Black-Scholes-Merton (no dividends)."""
    d1, d2 = bs_d1_d2(S, K, r, sigma, T)
    return S * norm_cdf(d1) - K * exp(-r * T) * norm_cdf(d2)


def bs_put(S: float, K: float, r: float, sigma: float, T: float) -> float:
    """European put price under Black-Scholes-Merton (no dividends)."""
    d1, d2 = bs_d1_d2(S, K, r, sigma, T)
    return K * exp(-r * T) * norm_cdf(-d2) - S * norm_cdf(-d1)


def implied_vol(price: float, S: float, K: float, r: float, T: float, kind: str = "call",
                lo: float = 1e-4, hi: float = 5.0, tol: float = 1e-8) -> float:
    """Implied volatility (annual decimal) that makes the Black-Scholes price equal `price`.

    Solved by bisection, which always converges because the price rises with sigma.
    `price` is per share, in the same units as S and K. Raises ValueError when the price
    is outside the no-arbitrage bounds, since no volatility can produce it.
    """
    if kind not in ("call", "put"):
        raise ValueError("kind must be 'call' or 'put'")
    if price <= 0 or S <= 0 or K <= 0 or T <= 0:
        raise ValueError("price, S, K and T must be positive")
    pv_k = K * exp(-r * T)
    lower, upper = (max(S - pv_k, 0.0), S) if kind == "call" else (max(pv_k - S, 0.0), pv_k)
    if not lower < price < upper:
        raise ValueError(f"price must be between {lower:.4f} and {upper:.4f} (no-arbitrage bounds)")
    f = bs_call if kind == "call" else bs_put
    if not f(S, K, r, lo, T) <= price <= f(S, K, r, hi, T):
        raise ValueError("implied volatility is outside the search range")
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        if f(S, K, r, mid, T) < price:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def straddle_price(S: float, K: float, r: float, sigma: float, T: float) -> float:
    """Cost today of a long straddle: one call plus one put, same strike K and expiry T."""
    return bs_call(S, K, r, sigma, T) + bs_put(S, K, r, sigma, T)


def straddle_payoff(S_T: float, K: float) -> float:
    """Straddle value at expiry, per share: |S_T - K|."""
    return abs(S_T - K)


def straddle_pnl(S_T: float, K: float, premium: float, r: float = 0.0, T: float = 0.0,
                 position: str = "long") -> float:
    """Profit at expiry per share. The premium paid today is grown at r to expiry.

    Long: payoff minus premium * e^(rT). Short is the exact negative.
    """
    if position not in ("long", "short"):
        raise ValueError("position must be 'long' or 'short'")
    pnl = straddle_payoff(S_T, K) - premium * exp(r * T)
    return pnl if position == "long" else -pnl


def straddle_breakevens(K: float, premium: float, r: float = 0.0, T: float = 0.0) -> tuple[float, float]:
    """Expiry prices where a long straddle breaks even: K minus and plus the grown premium."""
    cost = premium * exp(r * T)
    return K - cost, K + cost


def realized_vol(prices: list[float], periods_per_year: int = 252) -> float:
    """Annualized realized volatility (decimal) from a series of closing prices.

    Sample standard deviation of daily log returns times sqrt(periods_per_year).
    Needs at least three prices, all positive.
    """
    if len(prices) < 3:
        raise ValueError("need at least three prices")
    if any(not isfinite(p) or p <= 0 for p in prices):
        raise ValueError("prices must be positive, finite numbers (no blanks, nan or inf)")
    rets = [log(b / a) for a, b in zip(prices[:-1], prices[1:])]
    mean = sum(rets) / len(rets)
    var = sum((x - mean) ** 2 for x in rets) / (len(rets) - 1)
    return sqrt(var * periods_per_year)


def strangle_price(S: float, K_put: float, K_call: float, r: float, sigma: float, T: float) -> float:
    """Cost today of a long strangle: a put at K_put plus a call at K_call, with K_put <= K_call."""
    if K_put > K_call:
        raise ValueError("K_put must not exceed K_call")
    return bs_put(S, K_put, r, sigma, T) + bs_call(S, K_call, r, sigma, T)


def strangle_payoff(S_T: float, K_put: float, K_call: float) -> float:
    """Strangle value at expiry, per share: max(K_put - S_T, 0) + max(S_T - K_call, 0)."""
    if K_put > K_call:
        raise ValueError("K_put must not exceed K_call")
    return max(K_put - S_T, 0.0) + max(S_T - K_call, 0.0)


def strangle_pnl(S_T: float, K_put: float, K_call: float, premium: float, r: float = 0.0,
                 T: float = 0.0, position: str = "long") -> float:
    """Profit at expiry per share; premium grown at r to expiry. Short is the exact negative."""
    if position not in ("long", "short"):
        raise ValueError("position must be 'long' or 'short'")
    pnl = strangle_payoff(S_T, K_put, K_call) - premium * exp(r * T)
    return pnl if position == "long" else -pnl


def strangle_breakevens(K_put: float, K_call: float, premium: float, r: float = 0.0,
                        T: float = 0.0) -> tuple[float, float]:
    """Expiry prices where a long strangle breaks even: K_put minus and K_call plus the grown premium."""
    cost = premium * exp(r * T)
    return K_put - cost, K_call + cost


def norm_pdf(x: float) -> float:
    """Standard normal density n(x)."""
    return exp(-0.5 * x * x) / sqrt(2.0 * pi)


def straddle_vega(S: float, K: float, r: float, sigma: float, T: float) -> float:
    """Vega of a long straddle per share: change in price for a 1.00 (100 vol point) change in sigma.

    A call and a put with the same strike have the same vega, S * n(d1) * sqrt(T), so the
    straddle's vega is twice that. Divide by 100 for the change per 1 vol point.
    """
    d1, _ = bs_d1_d2(S, K, r, sigma, T)
    return 2.0 * S * norm_pdf(d1) * sqrt(T)


def straddle_theta(S: float, K: float, r: float, sigma: float, T: float) -> float:
    """Theta of a long straddle per share, per year (negative: the position loses value as time passes).

    Call theta + put theta = -S n(d1) sigma / sqrt(T) - r K e^(-rT) (2 N(d2) - 1).
    Divide by 365 for the change per calendar day.
    """
    d1, d2 = bs_d1_d2(S, K, r, sigma, T)
    return -S * norm_pdf(d1) * sigma / sqrt(T) - r * K * exp(-r * T) * (2.0 * norm_cdf(d2) - 1.0)


def suggest_trade(iv: float, rv: float, band: float = 0.01) -> str:
    """Which straddle bet the volatility gap points to: 'long', 'short' or 'none'.

    'none' when realized and implied volatility are within `band` of each other
    (0.01 = 1 vol point), because a gap that small is likely eaten by trading costs.
    """
    if band < 0:
        raise ValueError("band must not be negative")
    if abs(rv - iv) < band:
        return "none"
    return "long" if rv > iv else "short"
