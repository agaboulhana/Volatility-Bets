# Volatility bets

MSF 8615 Derivatives, Villanova University · Team: [names]

**Live app:** [Streamlit link, once deployed]

> **Using this template.** On this page, click **Use this template → Create a new repository**
> (one per team), then invite your teammates. Work in that new repository, not here: a Codespace
> opened on the template itself saves your commits as a fork of the template, which is public.
> Then replace every [bracketed] placeholder below and delete this note.

## The question
Is an option's price implying more or less volatility than the stock actually shows, and what does a straddle or strangle pay if you bet on that difference?

## Inputs and outputs
- **Inputs:** stock price, strike, days to expiry, risk-free rate (% per year), an at-the-money call's market price, and either a series of closing prices (pasted or uploaded CSV with a `Close` column) or a realized-volatility scenario. The payoff explorer takes a volatility assumption and one or two strikes.
- **Outputs:** implied volatility, realized volatility, the suggested bet (buy the straddle if realized > implied, sell it otherwise), straddle cost at implied vol and model value at realized vol, breakevens, premium per share and per 100-share contract, and a profit-at-expiry chart.

## Data
[Where each file in `data/` comes from, when it was saved, and what is observed versus assumed.]

| File in `data/` | Source | Date and time saved | Terms of use: can it be public? |
|---|---|---|---|
| | | | |

- Save market data as dated files, for example `cboe_spx-options_2026-10-20.csv`, and show the date
  on screen.
- Licensed data (Bloomberg, FactSet, Risk.net, WRDS, ...) does not go into a public repository or
  into AI tools. Keep it in `data/licensed/` (ignored by git) and run your code on it yourself.
- Hypothetical inputs and stress scenarios are fine. Label them as such.

## Method
All formulas are in `pricing.py`. Black-Scholes-Merton for European options on a non-dividend-paying stock (Hull, Ch. 15 [team: add section numbers]).
- **Implied volatility:** the sigma that makes the Black-Scholes call price equal the market price, found by bisection (price rises with sigma, so the answer is unique). Prices outside the no-arbitrage bounds are rejected.
- **Realized volatility:** sample standard deviation of daily log returns times √252 (252 trading days per year).
- **Straddle:** call + put at the same strike. Payoff at expiry |S_T − K|. Long P&L = payoff − premium·e^(rT); short is the negative. Breakevens K ± premium·e^(rT).
- **Strangle:** put at K_put plus call at K_call (K_put ≤ K_call). Payoff max(K_put − S_T, 0) + max(S_T − K_call, 0). Breakevens K_put − cost and K_call + cost.
- Units: rates and volatility as annual decimals in code (the app takes percent and divides by 100); time in years = calendar days / 365.

## Tests
Run `pytest`. Each test compares the code with a number checked independently:
- `tests/test_pricing.py`: Black-Scholes prices match Hull's Chapter 15 example; put-call parity holds.
- `tests/test_volatility.py`: implied vol recovers the sigma used to price an option (round trip, calls and puts, 5% to 150%); call and put give the same implied vol (parity); prices outside no-arbitrage bounds are rejected; straddle = 2c − (S − Ke^(−rT)) by parity; straddle price rises with vol; payoffs at expiry match hand calculations; P&L is zero at the breakevens; long + short = 0; a strangle with equal strikes equals a straddle; realized vol matches Python's `statistics.stdev`; constant growth has zero realized vol; bad inputs raise errors.
- Still to add (team): one worked implied-volatility example from Hull or DerivaGem, with its source.

The agent skill in `.agents/skills/check-the-numbers/` tells coding agents how to add checks like these.

## How to run
In a GitHub Codespace, or in VS Code on your laptop (first follow
[`docs/local-setup.md`](docs/local-setup.md); this also works where Codespaces are blocked):
```
pip install -r requirements.txt
pytest
streamlit run app.py
```
New to Streamlit? [`docs/streamlit.md`](docs/streamlit.md) explains how an app works (the script
reruns from top to bottom on every click), with caching, layout and deployment.

## Limitations
- Black-Scholes assumes constant volatility; real implied volatility differs by strike (the smile) and changes over time.
- "Edge" assumes future realized volatility equals the number entered. Past realized volatility is not a forecast.
- No dividends, European exercise, no bid-ask spread or commissions. The chart shows P&L at expiry only, not before.
- The realized-volatility scenario and every payoff-explorer input are hypothetical unless the team loads dated data into `data/`.

## AI use
[Short summary. Details in `AI_LOG.md`.]

## Team contributions
| Name | GitHub username | Main contributions |
|---|---|---|
| | | |

---

## Project objective: explain and verify
The team can explain what the app computes, why the method fits the question, and how each
displayed number was verified, and every member presents part of the group demo. The team is
responsible for the output, whoever or whatever wrote the code. The evidence: tests against
independent numbers (`tests/`) and `AI_LOG.md` (AI use, the critic's review, examiner practice),
scored against [`RUBRIC.md`](RUBRIC.md). Every member also makes at least one commit under their
own GitHub account (criterion 7).

## Files in this repository
| File | Who uses it | What it is for |
|---|---|---|
| `README.md` | You | This page: the question, data, method, checks, limitations and team |
| `AI_LOG.md` | You | How you used AI, the critic's findings and your fixes, and examiner practice |
| `RUBRIC.md` | You read it | How the app is graded |
| `AGENTS.md` | The agent | Standing rules it reads every session. Add a rule when it repeats a mistake |
| `PLAN.md` | The agent | Notes on the current task, so a new session can pick up where the last one stopped |
| `app.py`, `pricing.py`, `tests/`, `data/` | Code | The page, the formulas, the checks, the dated data files |
| `docs/` | You, when needed | Guides: [laptop setup](docs/local-setup.md), [coding agents](docs/agent-setup.md), [Streamlit](docs/streamlit.md), [git as a team](docs/git-and-teamwork.md) |

To read a `.md` file with its formatting: on github.com, click it. In a Codespace, right-click it
and choose **Open Preview** (Ctrl+Shift+V).

## Working with agents
Set up the agent you want with [`docs/agent-setup.md`](docs/agent-setup.md): GitHub Copilot (free
for students), Antigravity CLI, Codex or Claude Code. All of them read `AGENTS.md`. Use each tool's
built-in plan mode to plan a step. Two review helpers live in `.github/agents/`:
- `critic`: adversarial review in a new session; cannot edit files; findings go in `AI_LOG.md`
- `examiner`: asks practice questions for the group demo and scores them against `RUBRIC.md`

In Copilot, pick them from the agent menu. In other tools, start a new session and ask the agent
to read the file and follow it (`docs/agent-setup.md` has the prompt).

## Working as a team
See [`docs/git-and-teamwork.md`](docs/git-and-teamwork.md): pull before you start, one owner per
file, push when a piece of work is done, and what to do when git reports a merge conflict.
