# -*- coding: utf-8 -*-
"""
kolumpi_app.py - Orchestrator principal al aplicatiei Kolumpi Decision Engine.
"""

import streamlit as st

from kolumpi.state   import init_session_state
from kolumpi.sidebar import render_sidebar
from kolumpi.compute import run_compute
from kolumpi         import storage
from kolumpi.predict import generate_predictions
from kolumpi.constants import PRODUCTS

import kolumpi.tabs.predictii     as tab_predictii
import kolumpi.tabs.istoric       as tab_istoric
import kolumpi.tabs.balanta       as tab_balanta
import kolumpi.tabs.productie     as tab_productie
import kolumpi.tabs.aprovizionare as tab_aprovizionare
import kolumpi.tabs.pnl           as tab_pnl
import kolumpi.tabs.financiar     as tab_financiar
import kolumpi.tabs.hr            as tab_hr
import kolumpi.tabs.decizii       as tab_decizii
import kolumpi.tabs.solver        as tab_solver

st.set_page_config(
    page_title="Kolumpi Decision Engine",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# CSS minimal – stilizeaza doar ce Streamlit nu ofera nativ
st.markdown("""
<style>
/* Metrici mai mari si mai lizibile */
div[data-testid="stMetricValue"] { font-size: 1.4rem !important; font-weight: 700 !important; }
div[data-testid="stMetricLabel"] { font-size: 0.85rem !important; opacity: 0.85; }
div[data-testid="stMetricDelta"] { font-size: 0.8rem !important; }

/* Taburi mai lizibile */
.stTabs [data-baseweb="tab-list"] { gap: 4px; }
.stTabs [data-baseweb="tab"] { padding: 6px 14px; border-radius: 6px 6px 0 0; font-size: 0.9rem; }

/* Titluri sectiuni sidebar */
.stSidebar h3 { margin-top: 0.5rem !important; margin-bottom: 0.2rem !important; }

/* Tabele mai compacte */
.stDataFrame { font-size: 0.85rem; }
</style>
""", unsafe_allow_html=True)

init_session_state()

# ── Incarcare date istorice si generare predictii ─────────────────────────────
history = storage.get_all_history()
fg_stocks = {p: st.session_state.get(f"bs_fg_{p}", 0.0) for p in PRODUCTS}
predictions = generate_predictions(
    history, fg_stocks,
    safety_days=st.session_state.get("safety_days", 45),
    work_days=st.session_state.get("work_days", 21),
)

# ── Sidebar + Calcul ──────────────────────────────────────────────────────────
inputs = render_sidebar()
ctx    = run_compute(inputs, history)

# ── Header ────────────────────────────────────────────────────────────────────
n_hist = len(history)
st.title(f"🏭 Kolumpi — {inputs.luna}, Anul 1")
if n_hist == 0:
    st.info("**Incepe prin a introduce datele istorice** → tab-ul 📅 Istoric, apoi 🔮 Predictii se va popula automat.")
elif n_hist < 3:
    st.caption(f"📊 {n_hist} luni de date | Predictii cu acuratete limitata (minim recomandat: 3 luni)")
else:
    st.caption(f"📊 {n_hist} luni de date | Predictii active")

# ── KPI bar ───────────────────────────────────────────────────────────────────
k1, k2, k3, k4, k5, k6 = st.columns(6)

k1.metric("💶 Revenue",    f"€{ctx.revenue:,.0f}")
k2.metric(
    "📈 Profit Net",
    f"€{ctx.net_profit:,.0f}",
    f"{ctx.net_pct:.1f}%",
    delta_color="normal" if ctx.net_profit >= 0 else "inverse",
)
k3.metric(
    "⚙ Cutting",
    f"{ctx.cut_util:.1f}%",
    "✅ Optim" if 90 <= ctx.cut_util <= 100 else ("⚠ Sub 90%" if ctx.cut_util < 90 else "🔴 Depasit"),
    delta_color="off",
)
k4.metric(
    "📦 Packaging",
    f"{ctx.pack_util:.1f}%",
    "✅ Optim" if 90 <= ctx.pack_util <= 100 else ("⚠ Sub 90%" if ctx.pack_util < 90 else "🔴 Depasit"),
    delta_color="off",
)
k5.metric("🌟 Calitate",  f"{ctx.q_score:.0f}/100")
k6.metric(
    "🏦 Cash sf. lunii",
    f"€{ctx.est_cash_end_opt:,.0f}",
    "✅ OK" if 0 <= ctx.est_cash_end_opt <= ctx.cash_target_max else
    ("⚠ Surplus" if ctx.est_cash_end_opt > ctx.cash_target_max else "🔴 Negativ"),
    delta_color="off",
)
st.divider()

# ── Tab-uri ───────────────────────────────────────────────────────────────────
(tab_pred, tab_ist, tab_bs, tab_prod, tab_aprov,
 tab_pnl_tab, tab_fin, tab_hr_t, tab_dec, tab_sol) = st.tabs([
    "🔮 Predictii",
    "📅 Istoric",
    "📊 Balanta",
    "🏭 Productie",
    "🛒 Aprovizionare",
    "💰 P&L",
    "🏦 Trezorerie",
    "👥 HR",
    "📋 Decizii",
    "🔧 Solver",
])

with tab_pred:    tab_predictii.render(predictions, history)
with tab_ist:     tab_istoric.render()
with tab_bs:      tab_balanta.render(ctx)
with tab_prod:    tab_productie.render(ctx)
with tab_aprov:   tab_aprovizionare.render(ctx)
with tab_pnl_tab: tab_pnl.render(ctx)
with tab_fin:     tab_financiar.render(ctx)
with tab_hr_t:    tab_hr.render(ctx)
with tab_dec:     tab_decizii.render(ctx)
with tab_sol:     tab_solver.render(ctx)
