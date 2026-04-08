# -*- coding: utf-8 -*-
"""
tabs/aprovizionare.py – Tab "🛒 Aprovizionare"
Comparatie furnizori, plan MRP necesar net, stocuri optionale.
"""

import math
import pandas as pd
import streamlit as st

from kolumpi.compute import ComputeCtx
from kolumpi.constants import SUP_MP, SUP_PKG, SUP_MP_DELIV, MAT_LABEL, MAT_UNIT, MAT_KEYS, TRANSPORT


def _transport_cost(mat: str, qty: float) -> float:
    if qty <= 0:
        return 0.0
    return math.ceil(qty / TRANSPORT[mat]["lot"]) * TRANSPORT[mat]["cost"]


def render(ctx: ComputeCtx) -> None:
    i = ctx.inputs
    st.header(f"🛒 Plan Aprovizionare – {i.luna}")

    st.caption("💡 Stocurile initiale MP si PF se introduc in bara laterala (sidebar) → sectiunea **📦 Stocuri Initiale**.")

    # ── Comparatie furnizori ──────────────────────────────────────────────────
    ac1, ac2 = st.columns(2)
    with ac1:
        st.subheader("Comparatie Furnizori MP")
        mprows = []
        for sup in ["Fragan A", "Fragan B"]:
            op = SUP_MP[sup]["soap_olive"][i.q_idx]
            lp = SUP_MP[sup]["soap_lavender"][i.q_idx]
            tc = ctx.mat_order["soap_olive"] * op + ctx.mat_order["soap_lavender"] * lp
            mprows.append({
                "Furnizor":        sup,
                "Olive (€/kg)":    f"{op:.2f}",
                "Lavender (€/kg)": f"{lp:.2f}",
                "Cost Comanda (€)": f"{tc:,.2f}",
                "Livrare":         "100% imediat" if SUP_MP_DELIV[sup] == 1 else "60%+40% luna viit.",
                "Ales":            "✅" if sup == ctx.mp_sup else "",
            })
        st.dataframe(pd.DataFrame(mprows), use_container_width=True, hide_index=True)
        st.info(f"Furnizor selectat: **{ctx.mp_sup}**")
        if ctx.mp_sup == "Fragan B":
            delay = ctx.mp_cost * 0.4
            st.warning(f"⚠ Fragan B: €{delay:,.0f} soseste luna viitoare. Asigurati stoc tampon!")

    with ac2:
        st.subheader("Comparatie Furnizori Ambalaje")
        pkgrows = []
        for sup in ["Packa A", "Packa B"]:
            cp = {m: SUP_PKG[sup][m][i.q_idx] for m in ["plastic_case", "carton_case", "plastic_bags", "boxes"]}
            tc = sum(ctx.mat_order[m] * cp[m] for m in cp)
            pkgrows.append({
                "Furnizor":        sup,
                "Carcasa":         f"{cp['plastic_case']:.3f}",
                "Carton":          f"{cp['carton_case']:.3f}",
                "Pungi":           f"{cp['plastic_bags']:.3f}",
                "Cutii":           f"{cp['boxes']:.3f}",
                "Cost Total (€)":  f"{tc:,.2f}",
                "Ales":            "✅" if sup == ctx.pkg_sup else "",
            })
        st.dataframe(pd.DataFrame(pkgrows), use_container_width=True, hide_index=True)
        st.info(f"Furnizor selectat: **{ctx.pkg_sup}**")

    # ── Tabel MRP ─────────────────────────────────────────────────────────────
    st.subheader("📋 Necesar Net de Aprovizionat (cu stoc existent dedus)")
    st.caption("Formula MRP: Comanda = Necesar Productie + Stoc Siguranta Tinta – Stoc Existent (din Balanta)")

    ap_rows = []
    for m, lbl in MAT_LABEL.items():
        gross = ctx.mat_gross[m]
        exist = ctx.existing_rm[m]
        safe  = ctx.safety_qty[m]
        order = ctx.mat_order[m]
        price = (SUP_MP[ctx.mp_sup][m][i.q_idx]
                 if m in ["soap_olive", "soap_lavender"]
                 else SUP_PKG[ctx.pkg_sup][m][i.q_idx])
        cost  = order * price
        tr    = _transport_cost(m, order)
        unit  = MAT_UNIT[m]
        lots  = math.ceil(order / TRANSPORT[m]["lot"]) if order > 0 else 0
        ap_rows.append({
            "Material":         lbl,
            "Necesar Prod.":    f"{gross:,.1f} {unit}",
            "Stoc Existent":    f"{exist:,.1f} {unit}",
            "Stoc Sig. Tinta":  f"{safe:,.1f} {unit}",
            "DE COMANDAT":      f"{order:,.1f} {unit}",
            "Pret €/u":         f"{price:.3f}",
            "Cost MP (€)":      f"{cost:,.2f}",
            "Loturi Transp.":   lots,
            "Cost Transp. (€)": f"{tr:,.2f}",
            "TOTAL (€)":        f"{cost + tr:,.2f}",
        })
    st.dataframe(pd.DataFrame(ap_rows), use_container_width=True, hide_index=True)

    sc1, sc2, sc3, sc4 = st.columns(4)
    sc1.metric("Cost MP de comandat",      f"€{ctx.mp_cost:,.2f}")
    sc2.metric("Cost Ambalaje de comandat", f"€{ctx.pkg_cost:,.2f}")
    sc3.metric("Cost Transport",            f"€{ctx.transport_total:,.2f}")
    sc4.metric("TOTAL APROVIZIONARE",       f"€{ctx.mp_cost + ctx.pkg_cost + ctx.transport_total:,.2f}")

    if sum(ctx.existing_rm.values()) > 0:
        saved = sum(
            (ctx.mat_gross[m] + ctx.safety_qty[m]) *
            (SUP_MP[ctx.mp_sup][m][i.q_idx]
             if m in ["soap_olive", "soap_lavender"]
             else SUP_PKG[ctx.pkg_sup][m][i.q_idx])
            for m in MAT_KEYS
        ) - (ctx.mp_cost + ctx.pkg_cost)
        st.success(f"💰 Economie datorita stocului existent: ~€{max(0, saved):,.0f}")
