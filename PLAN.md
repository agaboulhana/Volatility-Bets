# PLAN.md

The team's working plan. Agents read and update this file, so a new session can pick up where
the last one stopped. Keep it short; replace old content instead of adding to it.

## Current goal
Volatility bets app: implied vs realized volatility straddle bet, plus a straddle/strangle payoff explorer.

## Decisions so far
- 2026-12-01: Two tabs: (1) straddle bet from implied vs realized vol, (2) payoff explorer for long/short straddles and strangles.
- 2026-12-01: Time = calendar days / 365; rates and vol as decimals in code, percent in the app.
- 2026-12-01: Implied vol by bisection (always converges); realized vol annualized with √252.

## Next steps
1. Get a worked implied-volatility example from Hull or DerivaGem and add it as a test.
2. Save a dated closing-price CSV in `data/` (source and date in README) and test realized vol on one row by hand.
3. Run the critic agent in a fresh session and log findings in AI_LOG.md.
4. Deploy on Streamlit Community Cloud.

## Open questions
- Which data source can we publish? (no licensed data in the public repo)
- Should realized vol use 252 or 365 and match the option's calendar-day expiry?
