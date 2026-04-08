# -*- coding: utf-8 -*-
"""
tabs/financiar.py – Tab "🏦 Financiar"
Scadentar credit, trezorerie, lichiditate, cash flow, piata de capital.
"""

import pandas as pd
import streamlit as st

from kolumpi.compute import ComputeCtx
from kolumpi.constants import LOAN_PARAMS, MONTHS, OD_M, SAV_ANN, STOCK_CM


def render(ctx: ComputeCtx) -> None:
    i = ctx.inputs
    st.header(f"🏦 Management Financiar – {i.luna}")
    fc1, fc2, fc3 = st.columns(3)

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
                "Sold Start": f"€{bal:,.2f}",
                "Dobanda":    f"€{intr:,.2f}",
                "Capital":    f"€{cap:,.2f}",
                "Asig.":      f"€{LOAN_PARAMS['insurance']:.2f}",
                "Sold Final": f"€{bend:,.2f}",
            })
            bal = bend
        st.dataframe(pd.DataFrame(sched), use_container_width=True, hide_index=True)
        st.metric("Rata lunara totala",    f"€{LOAN_PARAMS['payment']:,.2f}")
        st.metric("  din care dobanda",    f"€{ctx.loan_int:,.2f}")
        st.metric("  capital rambursat",   f"€{ctx.loan_cap:,.2f}")
        st.metric("Sold estimat sf. luna", f"€{ctx.loan_end:,.2f}")
        st.caption(
            f"Dobanda nominala: {LOAN_PARAMS['rate_m'] * 100:.2f}%/luna (3.60%/an) "
            f"| Luni ramase: {LOAN_PARAMS['months_left']}"
        )

    # ── Trezorerie & lichiditate ───────────────────────────────────────────────
    with fc2:
        st.subheader("Trezorerie")
        st.metric("Cash la inceput (din Balanta)", f"€{ctx.bs_cash:,.2f}")
        st.metric("Cont Economii",                 f"€{ctx.bs_savings:,.2f}")
        st.metric("Dobanda Economii luna (2%/an)", f"€{ctx.sav_income:,.2f}")
        st.divider()
        st.metric(
            "Cash brut sf. luna (inainte de transfer)", f"€{ctx.est_cash_end:,.2f}",
        )
        if ctx.est_cash_end < 0:
            od_cost = abs(ctx.est_cash_end) * OD_M
            st.error(f"🔴 Risc Overdraft! Dobanda lunara estimata: €{od_cost:,.2f}")

        # ── Optimizare cash ───────────────────────────────────────────────────
        st.divider()
        st.subheader("💰 Optimizare Cash")
        st.caption(f"Tinta: cash maxim €{ctx.cash_target_max:,.0f} la sf. lunii. "
                   f"Surplusul se transfera automat in cont economii.")
        if ctx.cash_transfer_to_sav > 0:
            st.success(
                f"✅ Transfer recomandat: **€{ctx.cash_transfer_to_sav:,.2f}** → Cont Economii"
            )
        oc1, oc2 = st.columns(2)
        oc1.metric("Cash sf. luna (dupa transfer)", f"€{ctx.est_cash_end_opt:,.2f}",
                   "✅ OK" if 0 <= ctx.est_cash_end_opt <= ctx.cash_target_max else
                   ("⚠ Atentie" if ctx.est_cash_end_opt > ctx.cash_target_max else "🔴 Negativ"))
        oc2.metric("Economii sf. luna (dupa transfer)", f"€{ctx.bs_savings_end:,.2f}",
                   f"+€{ctx.cash_transfer_to_sav:,.2f}" if ctx.cash_transfer_to_sav > 0 else "")
        st.divider()
        ca  = ctx.bs_cash + ctx.bs_savings + st.session_state["bs_receivables"]
        cl  = (st.session_state["bs_suppliers"] + st.session_state["bs_vat_coll"] +
               st.session_state["bs_income_tax"])
        liq = ca / cl if cl > 0 else 0
        st.metric("Active Curente",    f"€{ca:,.2f}")
        st.metric("Pasive Curente",    f"€{cl:,.2f}")
        st.metric("Ratio Lichiditate", f"{liq:.2f}x",
                  "✅ Sanatos" if liq > 1.5 else ("⚠ Atentie" if liq > 1 else "🔴 Risc"))
        st.divider()
        st.subheader("Cash Flow Estimat")
        cf_data = pd.DataFrame([
            {"Element": "Cash Start (Balanta)",       "€": f"€{ctx.bs_cash:,.2f}"},
            {"Element": "+ Incasari estimate (70%)",  "€": f"€{ctx.revenue * 0.7:,.2f}"},
            {"Element": "– Plati furnizori (80%)",    "€": f"€{-(ctx.mp_cost + ctx.pkg_cost) * 0.8:,.2f}"},
            {"Element": "– Salarii platite",          "€": f"€{-ctx.hr_brut:,.2f}"},
            {"Element": "– Rata credit",              "€": f"€{-LOAN_PARAMS['payment']:,.2f}"},
            {"Element": "+ Dobanda economii",         "€": f"€{ctx.sav_income:,.2f}"},
            {"Element": "Cash End Estimat",           "€": f"€{ctx.est_cash_end:,.2f}"},
        ])
        st.dataframe(cf_data, use_container_width=True, hide_index=True)

    # ── Piata de capital ──────────────────────────────────────────────────────
    with fc3:
        SPRICE = 10.22
        SVAR   = -0.11
        st.subheader("Piata de Capital")
        st.metric("Pret Actiune (Feb An1)", f"€{SPRICE:.2f}", f"{SVAR:+.2f}€")
        inv_stk = st.number_input("Suma in actiuni (€)", min_value=0.0, value=0.0, step=1000.0, key="inv_stk")
        if inv_stk > 0:
            units = int(inv_stk / SPRICE)
            cm_   = inv_stk * STOCK_CM
            st.metric("Unitati",    f"{units:,}")
            st.metric("Comision 1%", f"€{cm_:,.2f}")
            st.metric("Cost total",  f"€{inv_stk + cm_:,.2f}")
            if SVAR < 0:
                st.warning("Trend negativ recent. Considerati obligatiuni.")
        st.divider()
        st.subheader("Obligatiuni")
        inv_bnd = st.number_input("Suma in obligatiuni (€)", min_value=0.0, value=0.0, step=1000.0, key="inv_bnd")
        if inv_bnd > 0:
            st.metric("Randament lunar", f"€{inv_bnd * SAV_ANN / 12:,.2f}")
            st.metric("Randament anual", f"€{inv_bnd * SAV_ANN:,.2f}")
            st.info("Lichiditate scazuta – evitati blocarea capitalului operational.")
        if inv_stk + inv_bnd > 0:
            st.divider()
            st.metric(
                "Cash ramas dupa investitii",
                f"€{ctx.bs_cash - inv_stk - inv_bnd:,.2f}",
                "🔴 NEGATIV" if ctx.bs_cash - inv_stk - inv_bnd < 0 else "OK",
            )
