# -*- coding: utf-8 -*-
"""
tabs/decizii.py – Tab "📋 Decizii"
Foaie de decizii sintetica + recomandari automate.
"""

import pandas as pd
import streamlit as st

from kolumpi.compute import ComputeCtx
from kolumpi.constants import LOAN_PARAMS, PTAX, SUP_MP_DELIV


def render(ctx: ComputeCtx) -> None:
    i = ctx.inputs
    st.header(f"📋 Foaie de Decizii – {i.luna}, Anul 1")
    st.caption("Document generat automat pe baza tuturor parametrilor configurati")

    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Profitabilitate", "PROFIT ✅" if ctx.net_profit > 0 else "PIERDERE 🔴",
              f"€{ctx.net_profit:,.0f}")
    d2.metric("Cutting",  f"{ctx.cut_util:.1f}%",
              "✅ Optim" if 90 <= ctx.cut_util  <= 100 else ("⚠ Sub" if ctx.cut_util  < 90 else "🔴 Dep"))
    d3.metric("Packaging", f"{ctx.pack_util:.1f}%",
              "✅ Optim" if 90 <= ctx.pack_util <= 100 else ("⚠ Sub" if ctx.pack_util < 90 else "🔴 Dep"))
    d4.metric("Cash sf. luna", f"€{ctx.est_cash_end_opt:,.0f}",
              "✅ OK" if 0 <= ctx.est_cash_end_opt <= ctx.cash_target_max else
              ("⚠ Surplus" if ctx.est_cash_end_opt > ctx.cash_target_max else "🔴 Negativ"))

    st.divider()
    q_str = f"Q{i.q_soap+1}soap/Q{i.q_cut+1}cut/Q{i.q_pack+1}pack"
    def _terms_label(t):
        return "cash" if t == 0 else f"card {t}L"
    dist_str = " | ".join(
        f"{d.get('name','?')} {d.get('pct',0)*100:.0f}% {_terms_label(d.get('terms',0))}"
        for d in i.distributors
    )
    dec_rows = [
        {
            "Categorie":   "🏭 Productie",
            "Decizie":     f"{q_str} | Ctrl={i.ctrl}% | {sum(i.prod_qty.values()):,} buc",
            "Justificare": f"Cutting {ctx.cut_util:.1f}% | Packaging {ctx.pack_util:.1f}%",
            "Status":      "✅" if 90 <= ctx.cut_util <= 100 and 90 <= ctx.pack_util <= 100 else "⚠",
        },
        {
            "Categorie":   "🛒 MP",
            "Decizie":     f"{ctx.mp_sup} | Comanda €{ctx.mp_cost:,.0f}",
            "Justificare": "Livrare imediata" if SUP_MP_DELIV.get(ctx.mp_sup, 1) == 1 else "60% acum+40% luna viit.",
            "Status":      "✅" if SUP_MP_DELIV.get(ctx.mp_sup, 1) == 1 else "⚠",
        },
        {
            "Categorie":   "📦 Ambalaje",
            "Decizie":     f"{ctx.pkg_sup} Q{i.q_pack+1} | Comanda €{ctx.pkg_cost:,.0f}",
            "Justificare": f"Transport: €{ctx.transport_total:,.0f}",
            "Status":      "✅",
        },
        {
            "Categorie":   "💶 Revenue",
            "Decizie":     f"€{ctx.revenue:,.0f} | Marja {ctx.gm_pct:.1f}%",
            "Justificare": f"Profit net €{ctx.net_profit:,.0f} ({ctx.net_pct:.1f}%)",
            "Status":      "✅" if ctx.net_profit > 0 else "🔴",
        },
        {
            "Categorie":   "📊 Break-even",
            "Decizie":     f"€{ctx.breakeven:,.0f}",
            "Justificare": (f"Marja siguranta: {(ctx.revenue - ctx.breakeven) / ctx.revenue * 100:.1f}%"
                            if ctx.revenue > 0 else "N/A"),
            "Status":      "✅" if ctx.revenue > ctx.breakeven else "🔴",
        },
        {
            "Categorie":   "🏦 Credit",
            "Decizie":     f"Rata €{LOAN_PARAMS['payment']:,.2f} | Sold sf. €{ctx.loan_end:,.0f}",
            "Justificare": f"Dobanda €{ctx.loan_int:,.2f} | Capital €{ctx.loan_cap:,.2f}",
            "Status":      "✅",
        },
        {
            "Categorie":   "👥 HR",
            "Decizie":     f"{ctx.total_emp} angajati | Cost €{ctx.hr_cost:,.0f}/luna",
            "Justificare": f"Brut €{ctx.hr_brut:,} + contrib. 50% €{ctx.hr_brut * PTAX:,.0f}",
            "Status":      "✅",
        },
        {
            "Categorie":   "🌟 Calitate",
            "Decizie":     f"Scor {ctx.q_score:.0f}/100 | {q_str} + Ctrl {i.ctrl}%",
            "Justificare": f"Sapun {ctx.eff_soap:.3f}kg/u | Cut {ctx.eff_cut_h:.3f}h/u | Pack {ctx.eff_pack_h:.3f}h/u",
            "Status":      "✅" if ctx.q_score >= 70 else "⚠",
        },
        {
            "Categorie":   "📢 Distributie",
            "Decizie":     dist_str if dist_str else "Neconfigurat",
            "Justificare": f"Incasari pendinte: €{ctx.pending_receivables:,.0f} | Cash curent: €{ctx.cash_in_current:,.0f}",
            "Status":      "✅" if i.distributors else "⚠",
        },
        {
            "Categorie":   "📣 Promovare",
            "Decizie":     f"€{ctx.promo_cost:,.0f}/luna",
            "Justificare": f"{ctx.promo_cost / ctx.revenue * 100:.1f}% din revenue" if ctx.revenue > 0 else "—",
            "Status":      "✅",
        },
        {
            "Categorie":   "💰 Cash Optim",
            "Decizie":     f"Cash sf. luna: €{ctx.est_cash_end_opt:,.0f} (tinta max €{ctx.cash_target_max:,.0f})",
            "Justificare": (f"Transfer €{ctx.cash_transfer_to_sav:,.0f} → economii (sold nou: €{ctx.bs_savings_end:,.0f})"
                            if ctx.cash_transfer_to_sav > 0 else "Cash in tinta – niciun transfer necesar"),
            "Status":      "✅" if ctx.est_cash_end_opt <= ctx.cash_target_max and ctx.est_cash_end_opt >= 0 else "⚠",
        },
    ]
    st.dataframe(pd.DataFrame(dec_rows), width='stretch', hide_index=True)

    st.divider()
    st.subheader("💡 Recomandari Automate")
    recs = []
    if ctx.cut_util < 90:
        recs.append(f"🏭 Cutting {ctx.cut_util:.1f}% – sub optim. Mareste volumul cu ~{(90 / ctx.cut_util - 1) * 100:.0f}% pentru 90%.")
    if ctx.pack_util < 90:
        recs.append(f"📦 Packaging {ctx.pack_util:.1f}% – sub optim. Creste DuoBox/DuoPlas (consuma mai multe ore pack).")
    if ctx.cut_util > 100 or ctx.pack_util > 100:
        recs.append("🔴 Capacitate depasita! Reduce cantitatile sau organizeaza schimburi extra.")
    if ctx.gm_pct < 30:
        recs.append(f"💰 Marja bruta {ctx.gm_pct:.1f}% – sub 30%. Negociaza preturi MP mai bune sau creste pretul de vanzare.")
    if ctx.net_profit < 0:
        recs.append("🔴 Pierdere neta! Revizuieste costurile fixe sau mareste volumul.")
    if ctx.mp_sup == "Fragan B":
        recs.append("⚠ Fragan B – 40% din sapun soseste luna viitoare. Verifica stocul pentru continuitate.")
    if ctx.cash_transfer_to_sav > 0:
        recs.append(f"💰 Cash excedent €{ctx.est_cash_end:,.0f} depaseste tinta €{ctx.cash_target_max:,.0f}. "
                    f"Transfera €{ctx.cash_transfer_to_sav:,.0f} in cont economii → economii noi: €{ctx.bs_savings_end:,.0f}.")
    elif ctx.est_cash_end_opt < 0:
        recs.append(f"🔴 Cash negativ €{ctx.est_cash_end_opt:,.0f}! Risc overdraft – analizeaza costurile sau amana plati.")
    if ctx.q_score >= 80:
        recs.append(f"🌟 Calitate excelenta ({ctx.q_score:.0f}/100). Valorificati prin pozitionare premium si marketing.")
    if ctx.breakeven > 0 and ctx.revenue > ctx.breakeven * 1.3:
        recs.append(f"📈 Siguranta financiara buna ({(ctx.revenue / ctx.breakeven - 1) * 100:.0f}% peste BE). Puteti considera expansiunea.")
    if sum(ctx.existing_rm.values()) == 0:
        recs.append("📦 Stocuri initiale MP la zero. Introduceti cantitatile in bara laterala (Stocuri Initiale) pentru MRP precis.")
    if not recs:
        recs.append("✅ Toti indicatorii sunt in parametri optimi. Mentineti configuratia!")
    for r in recs:
        st.markdown(f"- {r}")

    st.divider()
    st.caption(
        f"Generat: {i.luna} An1 | {q_str} | Ctrl={i.ctrl} "
        f"| MP:{ctx.mp_sup} | Pkg:{ctx.pkg_sup} "
        f"| Ang:{ctx.total_emp} | Rev:€{ctx.revenue:,.0f} | Profit:€{ctx.net_profit:,.0f}"
    )
