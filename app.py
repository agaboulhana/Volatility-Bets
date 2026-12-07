"""Streamlit user interface for the volatility bets app.

Run locally or in a Codespace with:  streamlit run app.py
Streamlit reruns this whole script on every click or input change. See docs/streamlit.md.
All formulas live in pricing.py; this file only collects inputs and shows results.
"""
import altair as alt
import pandas as pd
import streamlit as st

from pricing import (implied_vol, realized_vol, straddle_breakevens, straddle_pnl,
                     straddle_price, strangle_breakevens, strangle_pnl, strangle_price)

st.set_page_config(page_title="Volatility bets", page_icon="📈", layout="centered")

# ---------------------------------------------------------------- Sidebar: how to use + glossary
with st.sidebar:
    st.header("How to use this app")
    st.markdown(
        "1. **Straddle bet tab:** enter an option's market price. The app finds the volatility "
        "the market is pricing in, compares it with how much the stock really moves, and suggests "
        "a bet.\n"
        "2. **Payoff explorer tab:** try straddles and strangles yourself and watch the profit chart change."
    )
    st.divider()
    st.header("Key terms")
    st.markdown(
        "- **Volatility:** how much a stock bounces around, as a % per year.\n"
        "- **Implied volatility:** the volatility baked into an option's price.\n"
        "- **Realized volatility:** how much the stock actually moved, from past prices.\n"
        "- **Straddle:** a call and a put at the same strike. Pays off on a big move either way.\n"
        "- **Strangle:** like a straddle but with two strikes. Cheaper, needs a bigger move.\n"
        "- **Long:** you buy it. You pay the premium and want a big move.\n"
        "- **Short:** you sell it. You collect the premium and want the stock to stay put.\n"
        "- **Breakeven:** the stock price at expiry where profit is exactly zero."
    )

st.title("Volatility bets")
st.caption(
    "Is an option's price implying more or less volatility than the stock actually shows, "
    "and what does a straddle or strangle pay if you bet on it?"
)
st.info(
    "Model assumptions: Black-Scholes-Merton, European options, no dividends, constant "
    "volatility and interest rate. Prices are per share; one US equity option contract is 100 shares."
)

with st.expander("New here? What this app does, in plain English"):
    st.markdown(
        "An option's price tells you how much the market **expects** a stock to move. "
        "If you think the stock will move **more** than that, options are cheap: buy a straddle. "
        "If you think it will move **less**, options are expensive: sell a straddle. "
        "This app measures both numbers, tells you which bet that points to, and shows what "
        "the bet pays at expiry."
    )

tab_bet, tab_explore = st.tabs(["Straddle bet: implied vs realized", "Payoff explorer"])


def pnl_chart(grid, pnl, breakevens, S):
    """Line chart of P&L at expiry with the breakevens and today's price marked."""
    df = pd.DataFrame({"Stock price at expiry": grid, "Profit per share": pnl})
    line = alt.Chart(df).mark_line().encode(x="Stock price at expiry", y="Profit per share")
    marks = pd.DataFrame({"x": [*breakevens, S], "label": ["Breakeven", "Breakeven", "Today's price"]})
    rules = alt.Chart(marks).mark_rule(strokeDash=[4, 4]).encode(x="x", color="label")
    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color="gray").encode(y="y")
    return (line + rules + zero).properties(height=320)


# ---------------------------------------------------------------- Tab 1
def straddle_bet_tab():
    """Tab 1. Returns early when an input is missing or invalid, so tab 2 still renders."""
    st.subheader("1. What volatility is the market pricing in?")
    st.write("Enter an at-the-money call's market price; the app solves for the implied volatility.")
    c1, c2 = st.columns(2)
    with c1:
        S = st.number_input("Stock price S (\\$)", value=100.0, min_value=0.01, key="S1")
        K = st.number_input("Strike K (\\$)", value=100.0, min_value=0.01, key="K1")
        T_days = st.number_input("Days to expiry (calendar)", value=30, min_value=1, key="T1")
    with c2:
        r = st.number_input("Risk-free rate r (% per year)", value=4.0, key="r1") / 100
        call_px = st.number_input("Call market price (\\$ per share)", value=4.00, min_value=0.01, key="c1")
    T = T_days / 365
    st.caption(f"Time to expiry: {T_days} days / 365 = {T:.4f} years.")

    try:
        iv = implied_vol(call_px, S, K, r, T, "call")
    except ValueError as err:
        st.error(f"No implied volatility for these inputs: {err}")
        return
    st.metric("Implied volatility", f"{iv:.2%}",
              help="Found by trying volatilities until the Black-Scholes price equals the market price.")
    st.caption(
        "What this means: the option is priced as if the stock will move about this much per year. "
        "A higher option price means the market expects bigger moves."
    )

    st.divider()
    st.subheader("2. How volatile has the stock actually been?")
    st.write(
        "Now measure how much the stock really moves. Paste or upload recent daily closing prices, "
        "or type in the volatility you expect."
    )
    source = st.radio(
        "Realized volatility from",
        ["Closing prices I paste or upload", "A number I enter (scenario)"],
        horizontal=True,
    )
    rv = None
    if source.startswith("Closing"):
        up = st.file_uploader("CSV with a 'Close' column, oldest first", type="csv")
        pasted = st.text_area("...or paste closing prices, one per line, oldest first")
        try:
            if up is not None:
                closes = pd.read_csv(up)["Close"].dropna().astype(float).tolist()
            else:
                closes = [float(x) for x in pasted.replace(",", "\n").split() if x.strip()]
            if closes:
                rv = realized_vol(closes)
                st.caption(f"{len(closes)} prices, {len(closes) - 1} daily log returns, annualized with √252.")
        except (ValueError, KeyError) as err:
            st.error(f"Could not compute realized volatility: {err}")
    else:
        rv = st.number_input("Realized volatility you expect (% per year)", value=20.0, min_value=0.1) / 100
        st.warning("Scenario: this realized volatility is your assumption, not observed data.")

    if rv is None:
        return
    st.metric("Realized volatility", f"{rv:.2%}", delta=f"{rv - iv:+.2%} vs implied", delta_color="off")

    st.divider()
    st.subheader("3. The bet")
    position = "long" if rv > iv else "short"
    if rv > iv:
        st.success("Realized is above implied: options look cheap, so the volatility bet is to **buy** the straddle.")
    else:
        st.success("Realized is at or below implied: options look rich, so the volatility bet is to **sell** the straddle.")

    premium = straddle_price(S, K, r, iv, T)
    fair = straddle_price(S, K, r, rv, T)
    lo, hi = straddle_breakevens(K, premium, r, T)
    m1, m2, m3 = st.columns(3)
    m1.metric("Straddle cost at implied vol", f"${premium:,.2f}",
              help="What the call and put cost together at today's market price, per share.")
    m2.metric("Straddle value at realized vol", f"${fair:,.2f}",
              help="What the same straddle would be worth if the market used your realized volatility.")
    m3.metric("Edge per share", f"${abs(fair - premium):,.2f}",
              help="The gap between the two: how mispriced the straddle looks to the model.")
    st.write(
        f"A {position} straddle breaks even at expiry if the stock ends below **\\${lo:,.2f}** "
        f"or above **\\${hi:,.2f}** (a long straddle profits outside that range, a short one inside it). "
        "Edge is a model estimate: it assumes realized volatility over the next "
        f"{T_days} days matches the number above."
    )
    grid = [S * (0.6 + 0.8 * i / 200) for i in range(201)]
    st.altair_chart(pnl_chart(grid, [straddle_pnl(x, K, premium, r, T, position) for x in grid], (lo, hi), S),
                    width="stretch")
    st.caption(
        "How to read this chart: the line is your profit or loss per share at expiry for each possible "
        "stock price. Above the gray line you make money; below it you lose. The dashed lines mark the "
        "breakevens and today's stock price. Multiply by 100 for one contract."
    )


with tab_bet:
    straddle_bet_tab()

# ---------------------------------------------------------------- Tab 2
with tab_explore:
    st.subheader("Try it yourself")
    st.write(
        "Pick a strategy and a side, then change the inputs and watch the chart. "
        "All inputs here are hypothetical."
    )
    strategy = st.radio("Strategy", ["Straddle", "Strangle"], horizontal=True)
    side = st.radio("Position", ["long", "short"], horizontal=True,
                    help="Long volatility profits from a big move; short volatility profits if the stock stays put.")
    c1, c2 = st.columns(2)
    with c1:
        S2 = st.number_input("Stock price S (\\$)", value=100.0, min_value=0.01, key="S2")
        sigma = st.number_input("Volatility sigma (% per year)", value=25.0, min_value=0.1, key="v2") / 100
        T2 = st.number_input("Days to expiry (calendar)", value=30, min_value=1, key="T2") / 365
    with c2:
        r2 = st.number_input("Risk-free rate r (% per year)", value=4.0, key="r2") / 100
        if strategy == "Straddle":
            Kp = Kc = st.number_input("Strike K (\\$)", value=100.0, min_value=0.01, key="K2")
        else:
            Kp = st.number_input("Put strike (\\$)", value=95.0, min_value=0.01)
            Kc = st.number_input("Call strike (\\$)", value=105.0, min_value=0.01)
            if Kp > Kc:
                st.error("The put strike must not be above the call strike.")
                st.stop()

    if strategy == "Straddle":
        prem = straddle_price(S2, Kc, r2, sigma, T2)
        lo2, hi2 = straddle_breakevens(Kc, prem, r2, T2)
        pnl_fn = lambda x: straddle_pnl(x, Kc, prem, r2, T2, side)  # noqa: E731
    else:
        prem = strangle_price(S2, Kp, Kc, r2, sigma, T2)
        lo2, hi2 = strangle_breakevens(Kp, Kc, prem, r2, T2)
        pnl_fn = lambda x: strangle_pnl(x, Kp, Kc, prem, r2, T2, side)  # noqa: E731

    m1, m2, m3 = st.columns(3)
    m1.metric("Premium per share", f"${prem:,.2f}")
    m2.metric("Per contract (×100)", f"${prem * 100:,.2f}")
    m3.metric("Breakevens", f"${lo2:,.2f} / ${hi2:,.2f}")
    worst = "the premium (plus interest)" if side == "long" else "unlimited on the upside"
    st.write(f"Maximum loss for a {side} {strategy.lower()}: {worst}.")
    grid2 = [S2 * (0.6 + 0.8 * i / 200) for i in range(201)]
    st.altair_chart(pnl_chart(grid2, [pnl_fn(x) for x in grid2], (lo2, hi2), S2), width="stretch")
    st.caption(
        "How to read this chart: a long position is a V. You pay the premium up front and profit if the "
        "stock moves far in either direction. A short position is the upside-down V. You collect the premium "
        "and keep it only if the stock stays between the breakevens. A strangle has a flat bottom (or top) "
        "between its two strikes: it costs less than a straddle but needs a bigger move to pay off."
    )
