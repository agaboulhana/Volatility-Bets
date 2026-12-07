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

# ---------------------------------------------------------------- Look and feel (display only)
NAVY, LIGHT, GREEN, RED = "#00205B", "#EEF2F8", "#1B7F4B", "#B42318"
st.markdown(f"""
<style>
.block-container {{ padding-top: 2rem; max-width: 920px; }}
.hero {{
    background: linear-gradient(135deg, {NAVY} 0%, #13418F 100%);
    color: white; border-radius: 18px; padding: 28px 32px; margin-bottom: 18px;
    box-shadow: 0 8px 24px rgba(0, 32, 91, 0.25);
}}
.hero h1 {{ color: white; font-size: 2.4rem; margin: 0 0 6px 0; padding: 0; }}
.hero p {{ color: #DCE6F7; font-size: 1.05rem; margin: 0 0 14px 0; }}
.chip {{
    display: inline-block; background: rgba(255,255,255,0.14); color: white;
    border: 1px solid rgba(255,255,255,0.25); border-radius: 999px;
    padding: 3px 12px; margin: 4px 6px 0 0; font-size: 0.82rem;
}}
.step {{
    display: inline-block; background: {NAVY}; color: white; border-radius: 999px;
    width: 30px; height: 30px; line-height: 30px; text-align: center;
    font-weight: 700; margin-right: 10px;
}}
.step-title {{ font-size: 1.35rem; font-weight: 700; color: {NAVY}; margin: 8px 0 2px 0; }}
.step-sub {{ color: #4A5568; margin: 0 0 10px 40px; }}
[data-testid="stMetric"] {{
    background: {LIGHT}; border: 1px solid #D5DEEC; border-radius: 14px;
    padding: 14px 18px; box-shadow: 0 2px 6px rgba(0, 32, 91, 0.06);
}}
[data-testid="stMetricValue"] {{ color: {NAVY}; font-weight: 700; }}
.verdict {{
    border-radius: 16px; padding: 20px 24px; margin: 10px 0 16px 0; color: white;
    box-shadow: 0 6px 18px rgba(0,0,0,0.15);
}}
.verdict .big {{ font-size: 1.7rem; font-weight: 800; letter-spacing: 0.5px; }}
.verdict .why {{ font-size: 1rem; opacity: 0.92; margin-top: 4px; }}
.stTabs [data-baseweb="tab"] {{ font-size: 1.05rem; font-weight: 600; padding: 10px 18px; }}
</style>
""", unsafe_allow_html=True)


def step_header(number, title, subtitle):
    """Numbered section header with a one-line explanation (display only)."""
    st.markdown(
        f'<div class="step-title"><span class="step">{number}</span>{title}</div>'
        f'<div class="step-sub">{subtitle}</div>',
        unsafe_allow_html=True,
    )


st.markdown("""
<div class="hero">
  <h1>📈 Volatility bets</h1>
  <p>Is an option's price implying more or less volatility than the stock actually shows,
  and what does a straddle or strangle pay if you bet on it?</p>
  <span class="chip">Black-Scholes-Merton</span>
  <span class="chip">European options</span>
  <span class="chip">No dividends</span>
  <span class="chip">Constant volatility and rate</span>
  <span class="chip">Prices per share · 1 contract = 100 shares</span>
</div>
""", unsafe_allow_html=True)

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
    line = alt.Chart(df).mark_line(color=NAVY, strokeWidth=3).encode(
        x="Stock price at expiry", y="Profit per share")
    marks = pd.DataFrame({"x": [*breakevens, S], "label": ["Breakeven", "Breakeven", "Today's price"]})
    rules = alt.Chart(marks).mark_rule(strokeDash=[4, 4], strokeWidth=2).encode(
        x="x", color=alt.Color("label", title=None,
                               scale=alt.Scale(domain=["Breakeven", "Today's price"], range=["#E07B00", "#6B7280"])))
    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color="gray").encode(y="y")
    return (line + rules + zero).properties(height=320)


# ---------------------------------------------------------------- Tab 1
def straddle_bet_tab():
    """Tab 1. Returns early when an input is missing or invalid, so tab 2 still renders."""
    step_header(1, "What volatility is the market pricing in?",
                "Enter an at-the-money call's market price; the app solves for the implied volatility.")
    box = st.container(border=True)
    c1, c2 = box.columns(2)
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
    step_header(2, "How volatile has the stock actually been?",
                "Paste or upload recent daily closing prices, or type in the volatility you expect.")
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
    step_header(3, "The bet", "Compare the two volatilities and see what the trade pays at expiry.")
    position = "long" if rv > iv else "short"
    if rv > iv:
        verdict, color = "BUY THE STRADDLE", GREEN
        why = (f"Realized volatility ({rv:.1%}) is above implied ({iv:.1%}). "
               "Options look cheap, so the bet is that the stock moves more than the market expects.")
    else:
        verdict, color = "SELL THE STRADDLE", RED
        why = (f"Realized volatility ({rv:.1%}) is at or below implied ({iv:.1%}). "
               "Options look expensive, so the bet is that the stock moves less than the market expects.")
    st.markdown(
        f'<div class="verdict" style="background:{color}"><div class="big">{verdict}</div>'
        f'<div class="why">{why}</div></div>',
        unsafe_allow_html=True,
    )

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
    step_header("✎", "Try it yourself",
                "Pick a strategy and a side, then change the inputs and watch the chart. "
                "All inputs here are hypothetical.")
    strategy = st.radio("Strategy", ["Straddle", "Strangle"], horizontal=True)
    side = st.radio("Position", ["long", "short"], horizontal=True,
                    help="Long volatility profits from a big move; short volatility profits if the stock stays put.")
    box2 = st.container(border=True)
    c1, c2 = box2.columns(2)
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
