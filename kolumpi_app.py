# -*- coding: utf-8 -*-
"""
kolumpi_app.py - Orchestrator principal al aplicatiei Kolumpi Decision Engine.
"""

import streamlit as st

from kolumpi.state   import init_session_state
from kolumpi.sidebar import render_sidebar
from kolumpi.compute import run_compute

import kolumpi.tabs.balanta        as tab_balanta
import kolumpi.tabs.productie      as tab_productie
import kolumpi.tabs.aprovizionare  as tab_aprovizionare
import kolumpi.tabs.pnl            as tab_pnl
import kolumpi.tabs.financiar      as tab_financiar
import kolumpi.tabs.hr             as tab_hr
import kolumpi.tabs.decizii        as tab_decizii
import kolumpi.tabs.solver         as tab_solver

st.set_page_config(
    page_title="Kolumpi Decision Engine",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

LIGHT = """<style>
body,.stApp{background:#f5f5f0!important;color:#1a1a1a!important}
.stSidebar{background:#e8e4d8!important}
</style>"""
DARK = """<style>
body,.stApp{background:#1a1a2e!important;color:#e0e0e0!important}
.stSidebar,.stSidebar *{background:#16213e!important;color:#e0e0e0!important}
.stTabs [data-baseweb="tab"]{color:#c0c0c0!important}
.stTabs [data-baseweb="tab"][aria-selected="true"]{color:#ffd700!important;border-bottom-color:#ffd700!important}
div[data-testid="stMetricValue"]{color:#ffd700!important}
h1,h2,h3,h4{color:#ffd700!important}
label{color:#e0e0e0!important}
.stButton>button{background:#0f3460!important;color:#ffd700!important;border:1px solid #ffd700!important}
.stSelectbox>div>div,.stNumberInput>div>div>input{background:#0f3460!important;color:#e0e0e0!important}
</style>"""

init_session_state()
st.markdown(DARK if st.session_state.dark_mode else LIGHT, unsafe_allow_html=True)

inputs = render_sidebar()
ctx    = run_compute(inputs)

st.title(f"🏭 Kolumpi Decision Engine — {inputs.luna}, Anul 1")
st.caption("Dashboard operational · date reale din balanta + specificatii Modificari.odt")

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("💶 Revenue",      f"€{ctx.revenue:,.0f}")
k2.metric("📈 Profit Net",   f"€{ctx.net_profit:,.0f}", f"{ctx.net_pct:.1f}%")
k3.metric("⚙ Cutting",      f"{ctx.cut_util:.1f}%",
          "✅ Optim" if 90 <= ctx.cut_util  <= 100 else ("⚠ Sub 90%" if ctx.cut_util  < 90 else "🔴 Depasit"))
k4.metric("📦 Packaging",    f"{ctx.pack_util:.1f}%",
          "✅ Optim" if 90 <= ctx.pack_util <= 100 else ("⚠ Sub 90%" if ctx.pack_util < 90 else "🔴 Depasit"))
k5.metric("🌟 Calitate",     f"{ctx.q_score:.0f}/100")
k6.metric("🏦 Cash estimat", f"€{ctx.est_cash_end_opt:,.0f}",
          "✅ OK" if 0 <= ctx.est_cash_end_opt <= ctx.cash_target_max else
          ("⚠ Surplus" if ctx.est_cash_end_opt > ctx.cash_target_max else "🔴 Negativ"))
st.divider()

tab_bs, tab_prod, tab_aprov, tab_pnl_tab, tab_fin, tab_hr_t, tab_dec, tab_sol = st.tabs([
    "📊 Balanta",
    "🏭 Productie",
    "🛒 Aprovizionare",
    "💰 P&L",
    "🏦 Financiar",
    "👥 HR",
    "📋 Decizii",
    "🔧 Solver",
])

with tab_bs:      tab_balanta.render(ctx)
with tab_prod:    tab_productie.render(ctx)
with tab_aprov:   tab_aprovizionare.render(ctx)
with tab_pnl_tab: tab_pnl.render(ctx)
with tab_fin:     tab_financiar.render(ctx)
with tab_hr_t:    tab_hr.render(ctx)
with tab_dec:     tab_decizii.render(ctx)
with tab_sol:     tab_solver.render(ctx)
