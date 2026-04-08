# -*- coding: utf-8 -*-
"""
tabs/balanta.py – Tab "📊 Balanta"
Inputuri complete pentru toate posturile bilantiere.
"""

import streamlit as st
from kolumpi.compute import ComputeCtx
from kolumpi.constants import LOAN_PARAMS


def render(ctx: ComputeCtx) -> None:
    st.header("📊 Balanta – Solduri Initiale (luna precedenta)")
    st.info(
        "Introduceti **toate** soldurile din balanta lunii **precedente** (= startul lunii curente). "
        "Stocurile de MP si PF se introduc ca **valoare totala neta** citita direct din balanta, "
        "astfel incat balanta sa se inchida corect."
    )

    bc1, bc2 = st.columns(2)

    # ─── ACTIV (stanga) ───────────────────────────────────────────────────────
    with bc1:
        st.subheader("ACTIV")

        with st.expander("🏗️ Imobilizari Corporale (valori NET)", expanded=True):
            st.number_input("Active necorporale (€)",         min_value=0.0, step=100.0,  format="%.2f", key="bs_intangible")
            st.number_input("Terenuri (€)",                   min_value=0.0, step=1000.0, format="%.2f", key="bs_land")
            st.number_input("Constructii – NET (€)",          min_value=0.0, step=1000.0, format="%.2f", key="bs_constructions")
            st.number_input("Masini & echipamente – NET (€)", min_value=0.0, step=1000.0, format="%.2f", key="bs_machines")
            fa_net = (st.session_state["bs_intangible"] + st.session_state["bs_land"] +
                      st.session_state["bs_constructions"] + st.session_state["bs_machines"])
            st.metric("Total Imobilizari Nete", f"€{fa_net:,.2f}")
            st.caption("Amortizare lunara calculata automat: cutting 3×€2,500 + packaging 4×€3,333 = €20,833/luna")

        st.markdown("**📦 Stocuri (valori nete din balanta)**")
        st.number_input(
            "Stoc Materii Prime – Total Net (€)",
            min_value=0.0, step=100.0, format="%.2f", key="bs_rm_total",
            help="Valoarea totala neta a stocului MP asa cum apare in balanta lunara",
        )
        st.number_input(
            "Stoc Produse Finite – Total Net (€)",
            min_value=0.0, step=100.0, format="%.2f", key="bs_fg_total",
            help="Valoarea totala neta a stocului PF asa cum apare in balanta lunara",
        )
        st.caption("💡 Cantitatile fizice individuale (pentru MRP precis) se introduc optional in tab-ul 🛒 Aprovizionare.")

        with st.expander("📄 Creante & TVA Deductibila", expanded=False):
            st.number_input("Clienti – creante (€)",       min_value=0.0, step=100.0, format="%.2f", key="bs_receivables")
            st.number_input("TVA Deductibila (€)",          min_value=0.0, step=100.0, format="%.2f", key="bs_ded_vat")
            st.number_input("Avans impozit pe profit (€)", min_value=0.0, step=100.0, format="%.2f", key="bs_tax_advance")

        with st.expander("💰 Disponibilitati", expanded=True):
            st.number_input("Cont economii / Saving (€)",   min_value=0.0, step=100.0, format="%.2f", key="bs_savings")
            st.number_input("Casa si conturi la banci (€)", step=100.0, format="%.2f", key="bs_cash")
            st.number_input("Titluri de plasament (€)",     min_value=0.0, step=100.0, format="%.2f", key="bs_securities")

        st.metric("TOTAL ACTIV", f"€{ctx.total_active:,.2f}")

    # ─── PASIV (dreapta) ──────────────────────────────────────────────────────
    with bc2:
        st.subheader("PASIV")

        with st.expander("🏛️ Capitaluri Proprii", expanded=True):
            st.number_input("Capital social (€)",             min_value=0.0, step=1000.0, format="%.2f", key="bs_capital")
            st.number_input("Rezerve legale (€)",             min_value=0.0, step=100.0,  format="%.2f", key="bs_legal_res")
            st.number_input("Rezerve optionale (€)",          min_value=0.0, step=100.0,  format="%.2f", key="bs_optional_res")
            st.number_input("Rezultat reportat (€)",          step=100.0, format="%.2f",                 key="bs_retained")
            st.number_input("Profit / Pierdere acumulat (€)", step=100.0, format="%.2f",                 key="bs_profit_loss")
            st.metric("Total Capitaluri Proprii", f"€{ctx.total_equity:,.2f}")

        with st.expander("🏦 Credit Bancar (Datorii pe TL)", expanded=True):
            st.number_input(
                "Sold credit la inceputul lunii (€)",
                min_value=0.0, step=100.0, format="%.2f", key="bs_loan_balance",
                help="Din extrasul de cont / scadentarul creditului",
            )
            st.caption(f"Rata lunara: €{LOAN_PARAMS['payment']:,.2f} | Dobanda: {LOAN_PARAMS['rate_m']*100:.2f}%/luna")

        with st.expander("📋 Datorii Curente", expanded=True):
            st.number_input("Furnizori de platit (€)",      min_value=0.0, step=100.0, format="%.2f", key="bs_suppliers")
            st.number_input("TVA Colectata (€)",            min_value=0.0, step=100.0, format="%.2f", key="bs_vat_coll")
            st.number_input("Impozit profit de platit (€)", min_value=0.0, step=100.0, format="%.2f", key="bs_income_tax")
            st.number_input("Descoperit de cont (€)",       min_value=0.0, step=100.0, format="%.2f", key="bs_overdraft")

        st.metric("TOTAL PASIV", f"€{ctx.total_pasive:,.2f}")

        st.divider()
        st.subheader("✅ Verificare Balanta")
        pa1, pa2, pa3 = st.columns(3)
        pa1.metric("Total Activ",  f"€{ctx.total_active:,.2f}")
        pa2.metric("Total Pasiv",  f"€{ctx.total_pasive:,.2f}")
        pa3.metric("Diferenta",    f"€{ctx.balance_diff:,.2f}",
                   "✅ Echilibrat" if abs(ctx.balance_diff) < 1 else "⚠ Diferenta")
        if abs(ctx.balance_diff) < 1:
            st.success("✅ Balanta este perfect echilibrata!")
        else:
            st.warning(f"⚠ Diferenta de €{abs(ctx.balance_diff):,.2f}. Verificati valorile introduse.")
