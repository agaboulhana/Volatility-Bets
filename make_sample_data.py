"""Create data/sample_closes_synthetic.csv: SYNTHETIC daily closing prices for demos and tests.

These are not real market prices. They follow geometric Brownian motion with
S0 = 100, drift 0 and volatility 25% per year (daily steps of 1/252 year), using a fixed
random seed so anyone can recreate the identical file:  python data/make_sample_data.py
"""
import csv
import random
from datetime import date, timedelta
from math import exp, sqrt
from pathlib import Path

SEED, S0, SIGMA, N_PRICES = 8615, 100.0, 0.25, 61
END = date(2026, 12, 4)  # last weekday date in the file

rng = random.Random(SEED)
dt = 1 / 252
prices = [S0]
for _ in range(N_PRICES - 1):
    prices.append(prices[-1] * exp(-0.5 * SIGMA**2 * dt + SIGMA * sqrt(dt) * rng.gauss(0, 1)))

days, d = [], END
while len(days) < N_PRICES:  # weekdays only, counting back from END
    if d.weekday() < 5:
        days.append(d)
    d -= timedelta(days=1)
days.reverse()

out = Path(__file__).parent / "sample_closes_synthetic.csv"
with out.open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Date", "Close"])
    for day, p in zip(days, prices):
        w.writerow([day.isoformat(), f"{p:.2f}"])
print(f"Wrote {out} ({N_PRICES} prices, oldest first)")
