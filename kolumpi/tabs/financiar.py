# -*- coding: utf-8 -*-
"""
tabs/financiar.py – Tab "🏦 Trezorerie & Finante"
Scadentar credit, trezorerie reala (incasari esalonate), lichiditate.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from kolumpi.compute   import ComputeCtx
from kolumpi.constants import LOAN_PARAMS, MONTHS, OD_M, SAV_ANN

_TERMS_LABEL = {0: "Cash", 1: "Card 1L", 2: "Card 2L", 3: "Card 3L"}


def render(ctx: ComputeCtx) -> None:
    i = ctx.inputs
    st.header(f"🏦 Trezorerie & Finante – {i.luna}")

    fc1, fc2 = st.columns([1, 1])

    # ── Scadentar credit ──────────────────────────────────────────────────────
    with fc1:
        st.subheader("Rambursare Credit")
        sched = []
        bal = ctx.loan_bal
        for idx in range(8):
            mi   = (2 + idx) % 12
            yr   = 1 + (2 + idx) // 12
            intr = bal * LOAN_PARAMS["rate_m"]
            cap  = LOAN_PARAMS["payment"] - intr - LOAN_PARAMS["insurance"]
            bend = bal - cap
            sched.append({
                "Luna":       f"{MONTHS[mi]} An{yr}",
                "Sold Start": f"€{bal:,.0f}",
                "Dobanda":    f"€{intr:,.0f}",
                "Capital":    f"€{cap:,.0f}",
                "Asig.":      f"€{LOAN_PARAMS['insurance']:.0f}",
                "Sold Final": f"€{bend:,.0f}",
            })
            bal = bend
        st.dataframe(pd.DataFrame(sched), width='stretch', hide_index=True)
        c1, c2 = st.columns(2)
        c1.metric("Rata lunara", f"€{LOAN_PARAMS['payment']:,.0f}")
        c2.metric("Sold sf. luna", f"€{ctx.loan_end:,.0f}")
        st.caption(
            f"Dobanda: {LOAN_PARAMS['rate_m'] * 100:.2f}%/luna (3.60%/an) "
            f"| Luni ramase: {LOAN_PARAMS['months_left']}"
        )

    # ── Trezorerie reala ──────────────────────────────────────────────────────
    with fc2:
        st.subheader("Trezorerie – Cash Flow Real")

        # Distribuitori configurati
        dist_info = " | ".join(
            f"{d.get('name','?')}: {d.get('pct',0)*100:.0f}% {_TERMS_LABEL.get(d.get('terms',0),'?')}"
            for d in i.distributors
        ) if i.distributors else "Niciun distribuitor configurat"
        st.caption(f"Distribuitori: {dist_info}")

        st.metric("Cash initial (Balanta)", f"€{ctx.bs_cash:,.0f}")
        st.metric("Cont Economii", f"€{ctx.bs_savings:,.0f}")
        st.divider()

        # Intrari cash
        st.markdown("**Intrari cash luna curenta**")
        intr1, intr2 = st.columns(2)
        intr1.metric("Incasari pendinte (luni ant.)", f"€{ctx.pending_receivables:,.0f}",
                     help="Sume din vanzarile anterioare cu card, ajunse la scadenta in luna aceasta.")
        intr2.metric("Incasari cash luna curenta", f"€{ctx.cash_in_current:,.0f}",
                     help="Portiunea din revenue-ul planificat ce se incaseaza instant (cash distribuitori).")
        st.metric("Total intrari", f"€{ctx.cash_in_total:,.0f}", delta_color="normal")

        st.divider()

        # Iesiri cash
        st.markdown("**Iesiri cash luna curenta**")
        ex1, ex2 = st.columns(2)
        ex1.metric("Plata MP (ajustat furnizor)", f"-€{ctx.mp_cash_payment:,.0f}",
                   help="Fragan A: 100% acum | Fragan B: 60% acum, 40% luna viitoare")
        ex2.metric("Ambalaje + Transport", f"-€{ctx.pkg_cost + ctx.transport_total:,.0f}")
        ex3, ex4 = st.columns(2)
        ex3.metric("HR (brut + contributii)", f"-€{ctx.hr_cost:,.0f}")
        ex4.metric("Promotie", f"-€{ctx.promo_cost:,.0f}")
        ex5, ex6 = st.columns(2)
        ex5.metric("Rata credit", f"-€{LOAN_PARAMS['payment']:,.0f}")
        ex6.metric("Impozit profit", f"-€{ctx.income_tax:,.0f}")

        st.divider()

        # Cash final
        cf_color = "normal" if ctx.est_cash_end >= 0 else "inverse"
        st.metric(
            "Cash brut sf. luna",
            f"€{ctx.est_cash_end:,.0f}",
            delta="OK" if ctx.est_cash_end >= 0 else "RISC OVERDRAFT",
            delta_color=cf_color,
        )
        if ctx.est_cash_end < 0:
            od = abs(ctx.est_cash_end) * OD_M
            st.error(f"🔴 Overdraft! Dobanda estimata: €{od:,.0f}/luna")

        # Transfer economii
        if ctx.cash_transfer_to_sav > 0:
            st.success(f"✅ Transfer automat: €{ctx.cash_transfer_to_sav:,.0f} → Cont Economii")

        oc1, oc2 = st.columns(2)
        oc1.metric("Cash final (dupa transfer)", f"€{ctx.est_cash_end_opt:,.0f}",
                   "✅ OK" if 0 <= ctx.est_cash_end_opt <= ctx.cash_target_max else
                   ("⚠ Surplus" if ctx.est_cash_end_opt > ctx.cash_target_max else "🔴 Negativ"))
        oc2.metric("Economii sf. luna", f"€{ctx.bs_savings_end:,.0f}",
                   f"+€{ctx.cash_transfer_to_sav:,.0f}" if ctx.cash_transfer_to_sav > 0 else "")

    st.divider()

    # ── Cash flow statement vizual ─────────────────────────────────────────────
    st.subheader("Cascada Cash Flow")
    cf_labels = [
        "Cash Start", "Incasari pendinte", "Incasari cash curent",
        "+ Dobanda economii",
        "– MP platit", "– Ambalaje+Transp", "– HR",
        "– Promotie", "– Rata credit", "– Impozit",
        "Cash Final"
    ]
    cf_vals = [
        ctx.bs_cash,
        ctx.pending_receivables,
        ctx.cash_in_current,
        ctx.sav_income,
        -ctx.mp_cash_payment,
        -(ctx.pkg_cost + ctx.transport_total),
        -ctx.hr_cost,
        -ctx.promo_cost,
        -LOAN_PARAMS["payment"],
        -ctx.income_tax,
        ctx.est_cash_end,
    ]
    measures = ["absolute"] + ["relative"] * (len(cf_labels) - 2) + ["total"]

    fig_cf = go.Figure(go.Waterfall(
        orientation="v",
        measure=measures,
        x=cf_labels, y=cf_vals,
        connector={"line": {"color": "rgba(100,100,100,0.4)"}},
        decreasing={"marker": {"color": "#e74c3c"}},
        increasing={"marker": {"color": "#27ae60"}},
        totals={"marker": {"color": "#2980b9" if ctx.est_cash_end >= 0 else "#e74c3c"}},
        text=[f"€{v:,.0f}" for v in cf_vals],
        textposition="outside",
    ))
    fig_cf.update_layout(
        title="Cash Flow Luna Curenta", height=420,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        yaxis={"gridcolor": "rgba(128,128,128,0.2)"}, font={"size": 10},
        xaxis={"tickangle": -30},
    )
    st.plotly_chart(fig_cf, width='stretch')

    # ── Lichiditate ────────────────────────────────────────────────────────────
    st.divider()
    st.subheader("Lichiditate")
    ca  = ctx.bs_cash + ctx.bs_savings + st.session_state["bs_receivables"]
    cl  = (st.session_state["bs_suppliers"] + st.session_state["bs_vat_coll"] +
           st.session_state["bs_income_tax"])
    liq = ca / cl if cl > 0 else 0
    lc1, lc2, lc3 = st.columns(3)
    lc1.metric("Active Curente", f"€{ca:,.0f}")
    lc2.metric("Pasive Curente", f"€{cl:,.0f}")
    lc3.metric("Ratio Lichiditate", f"{liq:.2f}x",
               "✅ Sanatos" if liq > 1.5 else ("⚠ Atentie" if liq > 1 else "🔴 Risc"))
