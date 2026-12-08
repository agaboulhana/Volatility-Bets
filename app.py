"""Streamlit user interface for the volatility bets app.

Run locally or in a Codespace with:  streamlit run app.py
Streamlit reruns this whole script on every click or input change. See docs/streamlit.md.
All formulas live in pricing.py; this file only collects inputs and shows results.
Everything in the "Look and feel" section is display only: it changes how the page looks,
not what it computes.
"""
from math import exp
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from pricing import (implied_vol, realized_vol, straddle_breakevens, straddle_pnl,
                     straddle_price, straddle_theta, straddle_vega, strangle_breakevens,
                     strangle_pnl, strangle_price, suggest_trade)

SAMPLE_FILE = Path(__file__).parent / "data" / "sample_closes_synthetic.csv"
NO_TRADE_BAND = 0.01   # 1 vol point: a smaller gap between realized and implied is "no clear edge"
MIN_RETURNS = 20       # fewer daily returns than this gives an unreliable realized volatility
ATM_TOLERANCE = 0.05   # warn when the strike is more than 5% away from the stock price

st.set_page_config(page_title="Volatility bets", page_icon="📈", layout="centered")

# ---------------------------------------------------------------- Look and feel (display only)
NAVY, BLUE, LIGHT, GREEN, RED, ORANGE = "#00205B", "#13418F", "#EEF2F8", "#1B7F4B", "#B42318", "#E07B00"
GRAY = "#4A5568"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, .stApp, .stMarkdown, p, label, input, textarea, button, h1, h2, h3 {{
    font-family: 'Inter', 'Segoe UI', sans-serif;
}}
.stApp {{ background: linear-gradient(180deg, #F6F8FC 0%, #FFFFFF 320px); }}
.block-container {{ padding-top: 4rem; padding-bottom: 3rem; max-width: 960px; }}

/* Sidebar */
[data-testid="stSidebar"] {{ background: {NAVY}; }}
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3,
[data-testid="stSidebar"] p, [data-testid="stSidebar"] li, [data-testid="stSidebar"] strong,
[data-testid="stSidebar"] span {{ color: #FFFFFF; }}
[data-testid="stSidebar"] hr {{ border-color: rgba(255,255,255,0.2); }}
[data-testid="stSidebar"] li {{ margin-bottom: 6px; }}

/* Header banner */
.hero {{
    background: linear-gradient(135deg, {NAVY} 0%, {BLUE} 100%);
    color: white; border-radius: 20px; padding: 30px 34px; margin-bottom: 20px;
    box-shadow: 0 10px 30px rgba(0, 32, 91, 0.25);
}}
.hero .eyebrow {{ text-transform: uppercase; letter-spacing: 2px; font-size: 0.75rem;
    color: #9FB6E0; font-weight: 700; margin-bottom: 4px; }}
.hero h1 {{ color: white; font-size: 2.5rem; font-weight: 800; margin: 0 0 8px 0; padding: 0; }}
.hero p {{ color: #DCE6F7; font-size: 1.05rem; margin: 0 0 14px 0; line-height: 1.5; }}
.chip {{
    display: inline-block; background: rgba(255,255,255,0.14); color: white;
    border: 1px solid rgba(255,255,255,0.25); border-radius: 999px;
    padding: 3px 12px; margin: 4px 6px 0 0; font-size: 0.8rem;
}}

/* Tabs: bold labels, navy when selected */
.stTabs [data-baseweb="tab-list"] {{ gap: 12px; }}
.stTabs [data-baseweb="tab"] p {{ font-size: 1.05rem; font-weight: 600; color: #4A5568; }}
.stTabs [data-baseweb="tab"][aria-selected="true"] p {{ color: {NAVY}; font-weight: 800; }}
.stTabs [data-baseweb="tab-highlight"] {{ background-color: {NAVY}; height: 3px; }}

/* Step headers */
.step-row {{ display: flex; align-items: center; gap: 12px; margin: 14px 0 2px 0; }}
.step {{ background: {NAVY}; color: white; border-radius: 10px; min-width: 34px; height: 34px;
    display: flex; align-items: center; justify-content: center; font-weight: 800; }}
.step-title {{ font-size: 1.35rem; font-weight: 700; color: {NAVY}; }}
.step-sub {{ color: #4A5568; margin: 2px 0 12px 46px; }}

/* Result cards */
[data-testid="stMetric"] {{
    background: white; border: 1px solid #D5DEEC; border-left: 5px solid {NAVY};
    border-radius: 14px; padding: 14px 18px; box-shadow: 0 4px 12px rgba(0, 32, 91, 0.07);
}}
[data-testid="stMetricValue"] {{ color: {NAVY}; font-weight: 800; }}
[data-testid="stMetricLabel"] p {{ font-weight: 600; color: #4A5568; }}

/* Input panels */
[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius: 16px; background: white;
    box-shadow: 0 4px 14px rgba(0, 32, 91, 0.06); }}

/* Verdict box */
.verdict {{ border-radius: 18px; padding: 22px 26px; margin: 10px 0 16px 0; color: white;
    box-shadow: 0 8px 22px rgba(0,0,0,0.15); }}
.verdict .label {{ text-transform: uppercase; letter-spacing: 2px; font-size: 0.75rem;
    opacity: 0.85; font-weight: 700; }}
.verdict .big {{ font-size: 1.8rem; font-weight: 800; letter-spacing: 0.5px; margin: 2px 0; }}
.verdict .why {{ font-size: 1rem; opacity: 0.95; }}

/* Explanation note */
.note {{ background: {LIGHT}; border-radius: 12px; padding: 12px 16px; color: #2D3748;
    font-size: 0.93rem; margin: 6px 0 10px 0; border: 1px solid #D5DEEC; }}

/* Footer */
.footer {{ text-align: center; color: #718096; font-size: 0.85rem; margin-top: 40px;
    padding-top: 16px; border-top: 1px solid #E2E8F0; }}
</style>
""", unsafe_allow_html=True)


def step_header(number, title, subtitle):
    """Numbered section header with a one-line explanation (display only)."""
    st.markdown(
        f'<div class="step-row"><div class="step">{number}</div>'
        f'<div class="step-title">{title}</div></div>'
        f'<div class="step-sub">{subtitle}</div>',
        unsafe_allow_html=True,
    )


def note(text):
    """Light-blue explanation box (display only)."""
    st.markdown(f'<div class="note">💡 {text}</div>', unsafe_allow_html=True)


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

# ---------------------------------------------------------------- Header
st.markdown("""
<div class="hero">
  <div class="eyebrow">MSF 8615 Derivatives · Villanova</div>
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

tab_bet, tab_explore = st.tabs(["📊  Straddle bet: implied vs realized", "🧪  Payoff explorer"])


def price_grid(S, lo, hi, n=200):
    """Stock prices for the profit chart: 60% to 140% of today's price, widened so both
    breakevens always appear on the chart (display only)."""
    left = max(0.0, min(0.6 * S, lo - 0.05 * S))
    right = max(1.4 * S, hi + 0.05 * S)
    return [left + (right - left) * i / n for i in range(n + 1)]


def pnl_chart(grid, pnl, breakevens, S):
    """Profit chart at expiry: green where you make money, red where you lose,
    with the breakevens and today's price marked."""
    df = pd.DataFrame({"Stock price at expiry": grid, "Profit per share": pnl})
    df["gain"] = df["Profit per share"].clip(lower=0)
    df["loss"] = df["Profit per share"].clip(upper=0)
    x = alt.X("Stock price at expiry", title="Stock price at expiry (per share)")
    gain = alt.Chart(df).mark_area(color=GREEN, opacity=0.18).encode(x=x, y="gain")
    loss = alt.Chart(df).mark_area(color=RED, opacity=0.18).encode(x=x, y="loss")
    line = alt.Chart(df).mark_line(color=NAVY, strokeWidth=3).encode(
        x=x, y=alt.Y("Profit per share", title="Profit per share"),
        tooltip=[alt.Tooltip("Stock price at expiry", format=",.2f"),
                 alt.Tooltip("Profit per share", format=",.2f")])
    marks = pd.DataFrame({"x": [*breakevens, S], "label": ["Breakeven", "Breakeven", "Today's price"]})
    rules = alt.Chart(marks).mark_rule(strokeDash=[5, 4], strokeWidth=2).encode(
        x="x", color=alt.Color("label", title=None, legend=alt.Legend(orient="top"),
                               scale=alt.Scale(domain=["Breakeven", "Today's price"],
                                               range=[ORANGE, "#6B7280"])))
    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color="#A0AEC0").encode(y="y")
    return (gain + loss + line + rules + zero).properties(height=340).configure_view(strokeWidth=0)


def vol_compare_chart(iv, rv):
    """Two bars: implied vs realized volatility, side by side (display only)."""
    df = pd.DataFrame({"Volatility": ["Implied (market)", "Realized (stock)"], "Percent": [iv * 100, rv * 100]})
    bars = alt.Chart(df).mark_bar(cornerRadiusEnd=6, height=28).encode(
        x=alt.X("Percent", title="% per year"),
        y=alt.Y("Volatility", title=None, sort=None),
        color=alt.Color("Volatility", legend=None,
                        scale=alt.Scale(domain=["Implied (market)", "Realized (stock)"], range=[NAVY, ORANGE])),
        tooltip=[alt.Tooltip("Percent", format=".2f")])
    text = bars.mark_text(align="left", dx=6, fontWeight="bold").encode(
        text=alt.Text("Percent", format=".1f"), color=alt.value("#2D3748"))
    return (bars + text).properties(height=110).configure_view(strokeWidth=0)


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
        r = st.number_input("Risk-free rate r (% per year)", value=4.0, min_value=-5.0, max_value=20.0,
                            key="r1") / 100
        call_px = st.number_input("Call market price (\\$ per share)", value=4.00, min_value=0.01, key="c1")
    T = T_days / 365
    st.caption(f"Time to expiry: {T_days} days / 365 = {T:.4f} years.")
    if abs(K / S - 1) > ATM_TOLERANCE:
        st.warning(f"The strike is {K / S - 1:+.1%} away from the stock price. This step expects an "
                   "at-the-money call (strike close to the stock price), so the implied volatility "
                   "may not represent the straddle well.")

    try:
        iv = implied_vol(call_px, S, K, r, T, "call")
    except ValueError as err:
        st.error(f"No implied volatility for these inputs: {err}")
        return
    st.metric("Implied volatility", f"{iv:.2%}",
              help="Found by trying volatilities until the Black-Scholes price equals the market price.")
    note("The option is priced as if the stock will move about this much per year. "
         "A higher option price means the market expects bigger moves.")

    step_header(2, "How volatile has the stock actually been?",
                "Paste or upload recent daily closing prices, or type in the volatility you expect.")
    box2 = st.container(border=True)
    with box2:
        source = st.radio(
            "Realized volatility from",
            ["Closing prices I paste or upload", "Sample data (synthetic)", "A number I enter (scenario)"],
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
                    if len(closes) - 1 < MIN_RETURNS:
                        st.warning(f"Only {len(closes) - 1} daily returns. With fewer than {MIN_RETURNS}, "
                                   "realized volatility is a rough estimate; add more prices if you can.")
            except (ValueError, KeyError) as err:
                st.error(f"Could not compute realized volatility: {err}")
        elif source.startswith("Sample"):
            sample = pd.read_csv(SAMPLE_FILE)
            closes = sample["Close"].astype(float).tolist()
            rv = realized_vol(closes)
            st.warning(f"Sample file data/{SAMPLE_FILE.name}: SYNTHETIC prices, not real market data. "
                       f"{len(closes)} daily closes dated {sample['Date'].iloc[0]} to {sample['Date'].iloc[-1]}, "
                       "generated on 2026-12-07 by data/make_sample_data.py (25% volatility, fixed seed).")
        else:
            rv = st.number_input("Realized volatility you expect (% per year)", value=20.0, min_value=0.1) / 100
            st.warning("Scenario: this realized volatility is your assumption, not observed data.")

    if rv is None:
        return
    v1, v2 = st.columns(2)
    v1.metric("Implied volatility", f"{iv:.2%}", help="What the option price says.")
    v2.metric("Realized volatility", f"{rv:.2%}", delta=f"{rv - iv:+.2%} vs implied", delta_color="off",
              help="What the stock actually does (or your scenario).")
    st.altair_chart(vol_compare_chart(iv, rv), width="stretch")

    step_header(3, "The bet", "Compare the two volatilities and see what the trade pays at expiry.")
    trade = suggest_trade(iv, rv, NO_TRADE_BAND)
    position = "long" if rv > iv else "short"
    if trade == "long":
        verdict, color = "BUY THE STRADDLE", GREEN
        why = (f"Realized volatility ({rv:.1%}) is above implied ({iv:.1%}). "
               "Options look cheap, so the bet is that the stock moves more than the market expects.")
    elif trade == "short":
        verdict, color = "SELL THE STRADDLE", RED
        why = (f"Realized volatility ({rv:.1%}) is below implied ({iv:.1%}). "
               "Options look expensive, so the bet is that the stock moves less than the market expects.")
    else:
        verdict, color = "NO CLEAR EDGE", GRAY
        why = (f"Realized ({rv:.1%}) and implied ({iv:.1%}) volatility are within "
               f"{NO_TRADE_BAND * 100:.0f} vol point of each other. A gap this small is likely used up by "
               f"trading costs. The numbers below show a {position} straddle for reference only.")
    st.markdown(
        f'<div class="verdict" style="background:{color}"><div class="label">The model suggests</div>'
        f'<div class="big">{verdict}</div><div class="why">{why}</div></div>',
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
    edge = fair - premium
    m3.metric("Edge per share (value − cost)", f"{'+' if edge >= 0 else '−'}${abs(edge):,.2f}",
              help="Model value minus market cost. Positive: the straddle looks cheap, which favors buying. "
                   "Negative: it looks expensive, which favors selling.")
    st.caption(
        f"Per contract (×100): cost \\${premium * 100:,.2f} · model value \\${fair * 100:,.2f} · "
        f"edge {'+' if edge >= 0 else '−'}\\${abs(edge) * 100:,.2f}"
    )
    st.write(
        f"A {position} straddle breaks even at expiry if the stock ends below **\\${lo:,.2f}** "
        f"or above **\\${hi:,.2f}** (a long straddle profits outside that range, a short one inside it). "
        "Edge is a model estimate: it assumes realized volatility over the next "
        f"{T_days} days matches the number above."
    )
    vega_pt = straddle_vega(S, K, r, iv, T) / 100
    theta_day = straddle_theta(S, K, r, iv, T) / 365
    g1, g2 = st.columns(2)
    g1.metric("Vega: per 1 vol point", f"${vega_pt:,.3f}",
              help="How much a long straddle's value changes if implied volatility rises by 1 point "
                   "(for example 20% to 21%), per share, at implied vol. This is what a volatility bet trades.")
    g2.metric("Theta: per calendar day", f"−${abs(theta_day):,.3f}" if theta_day < 0 else f"${theta_day:,.3f}",
              help="How much a long straddle's value changes as one day passes, everything else equal, "
                   "per share, at implied vol. Time decay works against the buyer.")
    st.caption(f"Per contract (×100): vega \\${vega_pt * 100:,.2f} per vol point · theta "
               f"{'−' if theta_day < 0 else ''}\\${abs(theta_day) * 100:,.2f} per day. Shown for a long straddle; a short straddle has the "
               "opposite signs (it loses when volatility rises and earns the time decay).")
    grid = price_grid(S, lo, hi)
    st.altair_chart(pnl_chart(grid, [straddle_pnl(x, K, premium, r, T, position) for x in grid], (lo, hi), S),
                    width="stretch")
    note("How to read this chart: the navy line is your profit or loss per share at expiry for each "
         "possible stock price. Green shading is where you make money, red is where you lose. The "
         "dashed lines mark the breakevens and today's price. Hover over the line to see exact numbers. "
         "Multiply by 100 for one contract.")


with tab_bet:
    straddle_bet_tab()

# ---------------------------------------------------------------- Tab 2
with tab_explore:
    step_header("✎", "Try it yourself",
                "Pick a strategy and a side, then change the inputs and watch the chart. "
                "All inputs here are hypothetical.")
    box3 = st.container(border=True)
    with box3:
        p1, p2 = st.columns(2)
        strategy = p1.radio("Strategy", ["Straddle", "Strangle"], horizontal=True)
        side = p2.radio("Position", ["long", "short"], horizontal=True,
                        help="Long volatility profits from a big move; short volatility profits if the stock stays put.")
        c1, c2 = st.columns(2)
        with c1:
            S2 = st.number_input("Stock price S (\\$)", value=100.0, min_value=0.01, key="S2")
            sigma = st.number_input("Volatility sigma (% per year)", value=25.0, min_value=0.1, key="v2") / 100
            T2 = st.number_input("Days to expiry (calendar)", value=30, min_value=1, key="T2") / 365
        with c2:
            r2 = st.number_input("Risk-free rate r (% per year)", value=4.0, min_value=-5.0, max_value=20.0,
                                 key="r2") / 100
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
    if side == "long":
        worst = f"the premium plus interest, \\${prem * exp(r2 * T2):,.2f} per share"
    else:
        # A short position loses below the lower breakeven too: at a stock price of zero the loss is lo2.
        down = (f"up to \\${lo2:,.2f} per share if the stock falls to zero" if lo2 > 0
                else "no loss even if the stock falls to zero")
        worst = f"unlimited if the stock rises; on the downside, {down}"
    st.write(f"Maximum loss for a {side} {strategy.lower()}: {worst}.")
    grid2 = price_grid(S2, lo2, hi2)
    st.altair_chart(pnl_chart(grid2, [pnl_fn(x) for x in grid2], (lo2, hi2), S2), width="stretch")
    note("How to read this chart: a long position is a V. You pay the premium up front and profit if the "
         "stock moves far in either direction. A short position is the upside-down V. You collect the "
         "premium and keep it only if the stock stays between the breakevens. A strangle has a flat bottom "
         "(or top) between its two strikes: it costs less than a straddle but needs a bigger move to pay off.")

# ---------------------------------------------------------------- Footer
st.markdown(
    '<div class="footer">Built for MSF 8615 Derivatives, Villanova University · '
    'Isabella Auletto, Amina Aboulhana, Alaina Rongione<br>'
    'Black-Scholes-Merton model. For learning, not investment advice.</div>',
    unsafe_allow_html=True,
)
