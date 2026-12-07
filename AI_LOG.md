# AI log

Three records in one file: how you used AI, what the critic found, and your examiner practice. Add
rows as you go; the rubric (criterion 5) looks for this file.

## 1. AI use
One row per meaningful use, as the syllabus requires. It also shows which parts you need to be able
to explain at the demo.

| Date | Who | Tool and model | What we asked | What we kept or changed | How we checked it |
|---|---|---|---|---|---|
| 2026-10-20 | (name) | GitHub Copilot, Auto | Explain pricing.py and the tests | Nothing changed | Read the code and ran pytest |
| 2026-12-01 | Alaina Rongione | Claude Code (Claude Opus 5.5) | Build an implied vs realized volatility straddle bet and a straddle/strangle payoff explorer, with tests | Kept the formulas, 33 tests and two-tab app; later moved misplaced files into data/ and tests/ | Ran pytest (all pass); clicked through both tabs ([commit](https://github.com/agaboulhana/Volatility-Bets/commit/80fd245003ada94707f042ab0249ad0eeea23878)) |
| 2026-12-07 | Isabella Auletto | ASK | Add the Hull implied-volatility example as a test; redesign layout, sidebar, glossary and theme | Kept the Hull test and new layout; updated README citations | Hull worked example passes in pytest ([commit](https://github.com/agaboulhana/Volatility-Bets/commit/393d03b5ae4bebb07d985b0be17bf4dcc1d4b100)) |
| 2026-12-07 | Amina Aboulhana | ASK | Add straddle vega and theta, a no-trade band, input warnings and synthetic sample data | Kept all; sample data labeled SYNTHETIC on screen | Greeks and trade tests in tests/test_greeks_and_trade.py pass ([commit](https://github.com/agaboulhana/Volatility-Bets/commit/15980041e988c7096e709c4d1db5f00c78dd5a0c)) |

## 2. Critic review
Run the critic agent in a **new chat session**, before each milestone and before the demo. Log every
finding, including the ones you decide not to fix, and say why. Check each finding yourself: a
second agent's opinion is not proof.

| Date | Commit reviewed | Finding | Severity (high/med/low) | What we did | Test added |
|---|---|---|---|---|---|
| | | | | | |

## 3. Examiner practice
Before the demo, run the examiner agent with `RUBRIC.md` and paste its report here. Practice scores
do not determine grades.

- Date and commit reviewed:
- Team members (3-5), GitHub usernames, and own-commit links:
- Evidence inspected and evidence it could not see:

| Criterion | Level | Maximum | Awarded | Evidence and next step |
|---|---|---|---|---|
| 1. Finance | | 25 | | |
| 2. Verification | | 25 | | |
| 3. Working app | | 10 | | |
| 4. Data and privacy | | 10 | | |
| 5. Agent supervision | | 10 | | |
| 6. Group presentation and demo (practice) | | 15 | | |

| Student | GitHub username | Own-account commit link | Criterion 7 (5 or 0) |
|---|---|---|---|
| | | | |

Use the level conversion in `RUBRIC.md`. Mark evidence the examiner could not see "not assessed",
and report a complete total only when every criterion is assessed.
