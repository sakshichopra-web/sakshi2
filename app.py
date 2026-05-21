import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

# ── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="SIP Financial Calculator",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;900&family=DM+Sans:wght@300;400;500;600&display=swap');

:root {
    --bg-primary:    #0d1117;
    --bg-card:       #161b22;
    --bg-card2:      #1c2333;
    --accent-gold:   #f0b429;
    --accent-teal:   #00d2d3;
    --accent-green:  #26de81;
    --accent-red:    #ff5e57;
    --text-primary:  #e6edf3;
    --text-muted:    #8b949e;
    --border:        #30363d;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
    background-color: var(--bg-primary);
    color: var(--text-primary);
}

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: var(--bg-card) !important;
    border-right: 1px solid var(--border);
}
section[data-testid="stSidebar"] * { color: var(--text-primary) !important; }

/* ── Hide Streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden; }

/* ── Main title ── */
.main-title {
    font-family: 'Playfair Display', serif;
    font-size: 2.6rem;
    font-weight: 900;
    background: linear-gradient(135deg, var(--accent-gold) 0%, var(--accent-teal) 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0;
    line-height: 1.15;
}
.main-subtitle {
    color: var(--text-muted);
    font-size: 0.95rem;
    font-weight: 400;
    margin-top: 0.3rem;
    letter-spacing: 0.04em;
}

/* ── KPI cards ── */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 1rem;
    margin: 1.5rem 0;
}
.kpi-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.3rem 1.5rem;
    position: relative;
    overflow: hidden;
    transition: transform 0.2s;
}
.kpi-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
}
.kpi-card.gold::before  { background: linear-gradient(90deg, var(--accent-gold), #f8e112); }
.kpi-card.teal::before  { background: linear-gradient(90deg, var(--accent-teal), #48dbfb); }
.kpi-card.green::before { background: linear-gradient(90deg, var(--accent-green), #0be881); }

.kpi-label {
    font-size: 0.75rem;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--text-muted);
    margin-bottom: 0.6rem;
}
.kpi-value {
    font-family: 'Playfair Display', serif;
    font-size: 1.75rem;
    font-weight: 700;
    line-height: 1;
}
.kpi-card.gold  .kpi-value { color: var(--accent-gold); }
.kpi-card.teal  .kpi-value { color: var(--accent-teal); }
.kpi-card.green .kpi-value { color: var(--accent-green); }

.kpi-sub {
    font-size: 0.78rem;
    color: var(--text-muted);
    margin-top: 0.4rem;
}

/* ── Section headers ── */
.section-header {
    font-family: 'Playfair Display', serif;
    font-size: 1.25rem;
    font-weight: 700;
    color: var(--text-primary);
    border-left: 3px solid var(--accent-gold);
    padding-left: 0.75rem;
    margin: 1.8rem 0 1rem 0;
}

/* ── DataFrame overrides ── */
[data-testid="stDataFrame"] {
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
    overflow: hidden;
}

/* ── Divider ── */
.custom-divider {
    height: 1px;
    background: linear-gradient(90deg, transparent, var(--border), transparent);
    margin: 1.5rem 0;
}

/* ── Sidebar inputs ── */
.stSlider > div { color: var(--text-primary) !important; }
label { color: var(--text-primary) !important; font-size: 0.85rem !important; }

/* ── Info box ── */
.info-box {
    background: var(--bg-card2);
    border: 1px solid var(--border);
    border-left: 3px solid var(--accent-teal);
    border-radius: 8px;
    padding: 0.85rem 1.1rem;
    font-size: 0.82rem;
    color: var(--text-muted);
    line-height: 1.6;
}
</style>
""", unsafe_allow_html=True)


# ── Helper ───────────────────────────────────────────────────────────────────
def fmt_inr(val):
    """Format a number as Indian Rupees with ₹ symbol and comma separators."""
    val = round(val, 2)
    s = f"{abs(val):,.2f}"
    parts = s.split(".")
    integer_part = parts[0].replace(",", "")
    # Indian numbering: last 3 digits, then groups of 2
    if len(integer_part) > 3:
        last3 = integer_part[-3:]
        rest  = integer_part[:-3]
        rest_grouped = ""
        for i, ch in enumerate(reversed(rest)):
            if i > 0 and i % 2 == 0:
                rest_grouped = "," + rest_grouped
            rest_grouped = ch + rest_grouped
        formatted = rest_grouped + "," + last3
    else:
        formatted = integer_part
    sign = "-" if val < 0 else ""
    return f"₹{sign}{formatted}.{parts[1]}"


def calculate_schedule(sip_monthly, annual_rate, premium, years):
    """
    Build year-by-year schedule.
    Opening balance for Year 1 = SIP × 12 months.
    """
    rate = annual_rate / 100.0
    rows = []

    opening = sip_monthly * 12          # Year-1 lumpsum from SIP

    for yr in range(1, years + 1):
        lumpsum       = opening
        interest_1yr  = lumpsum * rate
        total_value   = lumpsum + interest_1yr
        premium_60    = premium
        difference    = total_value - premium_60
        mf_interest   = difference * rate
        remaining     = difference + mf_interest

        rows.append({
            "Year":             yr,
            "Lumpsum":          lumpsum,
            "1 Year Interest":  interest_1yr,
            "Total Value":      total_value,
            "60% Premium":      premium_60,
            "Difference":       difference,
            "MF Interest":      mf_interest,
            "Remaining Amount": remaining,
        })

        opening = remaining          # cascade into next year

    return pd.DataFrame(rows)


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='padding:1rem 0 0.5rem 0;'>
        <span style='font-family:Playfair Display,serif;font-size:1.15rem;font-weight:700;
                     color:#f0b429;'>⚙ Calculator Inputs</span>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    sip_amount = st.number_input(
        "SIP Amount (₹ / month)",
        min_value=1_000,
        max_value=10_00_000,
        value=15_620,
        step=500,
        help="Monthly SIP contribution. Year-1 lumpsum = SIP × 12.",
    )

    annual_rate = st.slider(
        "Annual Interest Rate (%)",
        min_value=1.0,
        max_value=30.0,
        value=12.0,
        step=0.5,
        format="%.1f%%",
    )

    premium = st.number_input(
        "Fixed Annual Premium (₹)",
        min_value=10_000,
        max_value=50_00_000,
        value=3_05_000,
        step=5_000,
        help="Fixed yearly premium deducted from Total Value.",
    )

    duration = st.slider(
        "Duration (Years)",
        min_value=1,
        max_value=30,
        value=5,
        step=1,
    )

    st.markdown("---")
    st.markdown("""
    <div class='info-box'>
        <b style='color:#e6edf3;'>How it works</b><br>
        Each year's <em>Remaining Amount</em> becomes the next year's
        <em>Lumpsum</em>, creating a compounding cascade over the chosen duration.
    </div>
    """, unsafe_allow_html=True)


# ── Compute ───────────────────────────────────────────────────────────────────
df = calculate_schedule(sip_amount, annual_rate, premium, duration)

cumulative_invested = (sip_amount * 12) + (premium * duration)   # rough proxy
total_interest      = df["MF Interest"].sum() + df["1 Year Interest"].sum()
final_remaining     = df["Remaining Amount"].iloc[-1]


# ── Header ───────────────────────────────────────────────────────────────────
st.markdown('<div class="main-title">SIP Growth & Premium Calculator</div>', unsafe_allow_html=True)
st.markdown('<div class="main-subtitle">Year-wise compounding dashboard with premium deduction analysis</div>', unsafe_allow_html=True)
st.markdown('<div class="custom-divider"></div>', unsafe_allow_html=True)


# ── KPI Cards ────────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="kpi-grid">
  <div class="kpi-card gold">
    <div class="kpi-label">Cumulative Invested</div>
    <div class="kpi-value">{fmt_inr(sip_amount * 12)}</div>
    <div class="kpi-sub">Year-1 SIP corpus (₹{sip_amount:,}/mo × 12)</div>
  </div>
  <div class="kpi-card teal">
    <div class="kpi-label">Total Interest Earned</div>
    <div class="kpi-value">{fmt_inr(total_interest)}</div>
    <div class="kpi-sub">Sum of all annual interest over {duration} yr(s)</div>
  </div>
  <div class="kpi-card green">
    <div class="kpi-label">Final Remaining Amount</div>
    <div class="kpi-value">{fmt_inr(final_remaining)}</div>
    <div class="kpi-sub">Balance after Year {duration} premium deduction</div>
  </div>
</div>
""", unsafe_allow_html=True)


# ── Growth Chart ─────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">📊 Year-wise Growth Overview</div>', unsafe_allow_html=True)

col_c1, col_c2 = st.columns([3, 2])

with col_c1:
    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=df["Year"],
        y=df["Lumpsum"],
        name="Lumpsum (Opening)",
        marker_color="#f0b42966",
        marker_line_color="#f0b429",
        marker_line_width=1.5,
    ))
    fig.add_trace(go.Bar(
        x=df["Year"],
        y=df["60% Premium"],
        name="Premium Paid",
        marker_color="#ff5e5766",
        marker_line_color="#ff5e57",
        marker_line_width=1.5,
    ))
    fig.add_trace(go.Scatter(
        x=df["Year"],
        y=df["Remaining Amount"],
        name="Remaining Amount",
        mode="lines+markers",
        line=dict(color="#26de81", width=3),
        marker=dict(size=9, color="#26de81", line=dict(width=2, color="#0d1117")),
    ))
    fig.add_trace(go.Scatter(
        x=df["Year"],
        y=df["Total Value"],
        name="Total Value",
        mode="lines+markers",
        line=dict(color="#00d2d3", width=2, dash="dot"),
        marker=dict(size=7, color="#00d2d3"),
    ))

    fig.update_layout(
        barmode="group",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans", color="#e6edf3", size=12),
        legend=dict(
            orientation="h",
            yanchor="bottom", y=1.02,
            xanchor="right",  x=1,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=11),
        ),
        xaxis=dict(
            title="Year",
            tickmode="linear",
            dtick=1,
            gridcolor="#30363d",
            showline=True,
            linecolor="#30363d",
        ),
        yaxis=dict(
            title="Amount (₹)",
            gridcolor="#30363d",
            showline=True,
            linecolor="#30363d",
            tickprefix="₹",
        ),
        margin=dict(l=10, r=10, t=40, b=10),
        height=380,
    )
    st.plotly_chart(fig, use_container_width=True)

with col_c2:
    # Pie: interest vs premium vs seed
    seed   = sip_amount * 12
    tot_p  = premium * duration
    tot_i  = total_interest

    pie_fig = go.Figure(go.Pie(
        labels=["Initial SIP Corpus", "Premiums Paid", "Total Interest"],
        values=[seed, tot_p, tot_i],
        hole=0.55,
        marker=dict(colors=["#f0b429", "#ff5e57", "#26de81"],
                    line=dict(color="#0d1117", width=2)),
        textinfo="label+percent",
        textfont=dict(size=11, color="#e6edf3"),
        insidetextorientation="radial",
    ))
    pie_fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        font=dict(family="DM Sans", color="#e6edf3"),
        margin=dict(l=10, r=10, t=30, b=10),
        height=380,
        annotations=[dict(
            text=f"<b>{fmt_inr(seed + tot_i)}</b>",
            x=0.5, y=0.5,
            font=dict(size=13, color="#e6edf3"),
            showarrow=False,
        )],
    )
    st.plotly_chart(pie_fig, use_container_width=True)


# ── Data Table ───────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">📋 Year-wise Detailed Breakdown</div>', unsafe_allow_html=True)

display_df = df.copy()
display_df.set_index("Year", inplace=True)

for col in display_df.columns:
    display_df[col] = display_df[col].apply(fmt_inr)

st.dataframe(
    display_df,
    use_container_width=True,
    height=min(60 + len(df) * 45, 500),
)


# ── Formula Reference ────────────────────────────────────────────────────────
st.markdown('<div class="custom-divider"></div>', unsafe_allow_html=True)
with st.expander("📐 Formula Reference", expanded=False):
    st.markdown("""
    | Step | Column | Formula |
    |------|--------|---------|
    | 1 | **Lumpsum** | Opening balance of the year |
    | 2 | **1 Year Interest** | Lumpsum × Annual Rate % |
    | 3 | **Total Value** | Lumpsum + 1 Year Interest |
    | 4 | **60% Premium** | Fixed annual premium input |
    | 5 | **Difference** | Total Value − 60% Premium |
    | 6 | **MF Interest** | Difference × Annual Rate % |
    | 7 | **Remaining Amount** | Difference + MF Interest |
    | 8 | **Next Year Opening** | = Remaining Amount of current year |

    > **Year-1 Lumpsum** = SIP Monthly Amount × 12 months
    """)

st.markdown("""
<div style='text-align:center;color:#8b949e;font-size:0.75rem;margin-top:2rem;'>
    Built with Streamlit · All calculations are indicative and for planning purposes only.
</div>
""", unsafe_allow_html=True)