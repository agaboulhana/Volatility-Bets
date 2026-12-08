# AI log

Three records in one file: how you used AI, what the critic found, and your examiner practice. Add
rows as you go; the rubric (criterion 5) looks for this file.

## 1. AI use
One row per meaningful use, as the syllabus requires. It also shows which parts you need to be able
to explain at the demo.

| Date | Who | Tool and model | What we asked | What we kept or changed | How we checked it |
|---|---|---|---|---|---|
| 2026-12-01 | Alaina Rongione | Claude Code (Claude Opus 5.5) | Build an implied vs realized volatility straddle bet and a straddle/strangle payoff explorer, with tests | Kept the formulas, 33 tests and two-tab app; later moved misplaced files into data/ and tests/ | Ran pytest (all pass); clicked through both tabs ([commit](https://github.com/agaboulhana/Volatility-Bets/commit/80fd245003ada94707f042ab0249ad0eeea23878)) |
| 2026-12-07 | Isabella Auletto | Claude (Anthropic) | Add the Hull implied-volatility example as a test; redesign layout, sidebar, glossary and theme | Kept the Hull test and new layout; updated README citations | Hull worked example passes in pytest ([commit](https://github.com/agaboulhana/Volatility-Bets/commit/393d03b5ae4bebb07d985b0be17bf4dcc1d4b100)) |
| 2026-12-07 | Amina Aboulhana | Claude (Anthropic) | Add straddle vega and theta, a no-trade band, input warnings and synthetic sample data | Kept all; sample data labeled SYNTHETIC on screen | Greeks and trade tests in tests/test_greeks_and_trade.py pass ([commit](https://github.com/agaboulhana/Volatility-Bets/commit/15980041e988c7096e709c4d1db5f00c78dd5a0c)) |
| 2026-12-07 | Isabella Auletto | GitHub Copilot (critic agent, fresh session) | Critic review of pricing.py, app.py, README.md and tests on main (75fa312) | No code changed by the critic; logged 4 findings in section 2 | Reproduced each finding in Python; checked the critic's numbers (IV 33.59%, straddle $7.67) against the app |
| 2026-12-07 | Isabella Auletto | Claude (Anthropic) | Fix critic findings 1 and 4 | Kept: realized_vol rejects nan/inf; pricing rejects rates outside -100% to 100%; app limits rate input to -5% to 20%; 4 new tests | All 72 tests pass; confirmed realized_vol([100, nan, 101, 102]) now raises an error |

## 2. Critic review
Run the critic agent in a **new chat session**, before each milestone and before the demo. Log every
finding, including the ones you decide not to fix, and say why. Check each finding yourself: a
second agent's opinion is not proof.

| Date | Commit reviewed | Finding | Severity (high/med/low) | What we did | Test added |
|---|---|---|---|---|---|
| 2026-12-07 | 75fa312 | realized_vol returns NaN for non-finite prices (e.g. "nan" pasted) instead of raising an error | med | Fixed: realized_vol now rejects nan and inf; the app shows the error message | test_realized_vol_rejects_non_finite_prices |
| 2026-12-07 | 75fa312 | Realized vol always annualizes with 252, so weekly or irregular prices give a wrong result | med | Confirmed. Not fixed: the app asks for daily closes; added to README Limitations | None |
| 2026-12-07 | 75fa312 | Exactly a 1-point gap (20% vs 21%) shows "no clear edge" because of floating-point rounding | low | Confirmed (21% - 20% computes as 0.00999...). Disagree it matters: the README says the bet needs MORE than 1 point, so the result matches our rule | None |
| 2026-12-07 | 75fa312 | Extreme risk-free rates (e.g. -1000%) cause a math overflow error | low | Fixed: app limits the rate to -5% to 20%; pricing rejects rates outside -100% to 100% | test_pricing_rejects_extreme_rates |

## 3. Examiner practice
Before the demo, run the examiner agent with `RUBRIC.md` and paste its report here. Practice scores
do not determine grades.

**Date:** 2026-12-07

**Version reviewed:** [9f492ce](https://github.com/agaboulhana/Volatility-Bets/commit/9f492ce6fdc393a94b867b788b804f95e02e8181)

**Evidence inspected:** README.md, pricing.py, app.py, tests, AI_LOG.md, and the supplied
pytest output. The examiner could not directly run or observe the app and received no screenshots
or recording. The supplied pytest report states 68 tests passed. The app is not deployed to
Streamlit Cloud. The critic log is blank. These are not zero-performance findings.

**Roster:**

| Student | GitHub username | Own-account commit |
|---|---|---|
| Alaina Rongione | alainarongione | [e691f86](https://github.com/agaboulhana/Volatility-Bets/commit/e691f86c6d0b0b4829243b4ae1b0cf7b637eb012) |
| Isabella Auletto | iauletto | [393d03b](https://github.com/agaboulhana/Volatility-Bets/commit/393d03b5ae4bebb07d985b0be17bf4dcc1d4b100) |
| Amina Aboulhana | agaboulhana | [1598004](https://github.com/agaboulhana/Volatility-Bets/commit/15980041e988c7096e709c4d1db5f00c78dd5a0c) |

**Practice questions and responses:**

1. **Financial question:** The team explained that the app compares implied with realized
   volatility and identifies whether a straddle or strangle looks attractive. It also identified
   IV, RV, the trade suggestion, edge, and breakevens as important outputs.
2. **Central calculation:** The team explained implied-volatility bisection, annualized daily
   log-return volatility, straddle cost, P&L, and breakevens. It should explicitly state that
   volatility and rates are annual decimals and time is in years.
3. **Independent check:** The team cited Hull worked examples, put-call parity, round trips,
   hand-calculated payoffs, realized-volatility calculations, and invalid-input tests. It correctly
   noted that the tests do not establish that Black-Scholes is the best real-market model.
4. **Failure case:** The team explained that a $150 call on a $100 stock has no valid
   Black-Scholes implied volatility. The app should reject it and display the no-arbitrage range
   rather than a fake IV.
5. **Limitation:** The team identified that historical or entered future volatility may not predict
   the next 30 days. It explained that the app labels this as a scenario rather than presenting it
   as a forecast.
6. **Presentation division:** The team assigned Isabella to the financial question and assumptions,
   Alaina to the live first tab, and Amina to the live second tab. It proposed hand-checking
   breakevens and running pytest during the demo.

**Corrective feedback:** Explain the premium's time value consistently: straddle P&L is payoff
minus premium grown at \(e^{rT}\), and breakevens are \(K \pm premium \times e^{rT}\). In the
presentation, distinguish observed pasted/uploaded prices from synthetic or entered scenarios.

**Criterion assessment:**

| Criterion | Level | Maximum | Awarded | Evidence and next step |
|---|---|---|---|---|
| 1. Financial question, method, and correctness | 3 | 25 | 21.25 | README.md and pricing.py provide a bounded question and appropriate annualized methods. Next: state units and the premium-growth convention explicitly in the demo. |
| 2. Independent verification and tests | 4 | 25 | 25.00 | Hull examples, parity, round trips, finite differences, hand payoffs, and failure tests are traceable. Supplied output: 68 passed. Next: explain tolerances and that tests cannot prove model adequacy. |
| 3. Working app and reproducibility | 3 | 10 | 8.50 | Local-run instructions, dependencies, sample data, and clear tabs support reproduction. The examiner could not directly verify the running interface or deployment. Next: keep the app running and show an invalid-input case live. |
| 4. Data, assumptions, and privacy | 4 | 10 | 10.00 | The README separates synthetic, observed, and scenario data and identifies assumptions and limitations. Next: state data dates and permitted sources verbally during the demo. |
| 5. Agent supervision, critic review, disclosure | 2 | 10 | 6.50 | AI use is disclosed, but the critic section contains no completed review and follow-up evidence. Next: complete a fresh critic review and record findings, fixes, or justified disagreements. |
| 6. Group presentation and demo practice | 3 | 15 | 12.75 | Responses covered the purpose, calculation, check, changed input, limitation, and decisions. Next: rehearse an actual demo; every member should explain and verify at least one item. |

**Team subtotal:** 80.25, reported as **80.3 / 95**.

**Criterion 7:**

| Student | GitHub username | Own-account commit link | Criterion 7 (5 or 0) |
|---|---|---|---|
| Alaina Rongione | alainarongione | [e691f86](https://github.com/agaboulhana/Volatility-Bets/commit/e691f86c6d0b0b4829243b4ae1b0cf7b637eb012) | 5 |
| Isabella Auletto | iauletto | [393d03b](https://github.com/agaboulhana/Volatility-Bets/commit/393d03b5ae4bebb07d985b0be17bf4dcc1d4b100) | 5 |
| Amina Aboulhana | agaboulhana | [1598004](https://github.com/agaboulhana/Volatility-Bets/commit/15980041e988c7096e709c4d1db5f00c78dd5a0c) | 5 |

**Criterion 7 subtotal:** 15 / 15.

These are practice estimates; the instructor determines grades. This practice did not prove numerical
correctness, privacy compliance, or that every student understands the whole app.
