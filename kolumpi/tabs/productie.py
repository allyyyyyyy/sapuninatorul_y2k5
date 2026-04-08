# -*- coding: utf-8 -*-
"""
tabs/productie.py – Tab "🏭 Productie"
BOM efectiv, utilizare utilaje, plan productie detaliat.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from kolumpi.compute import ComputeCtx
from kolumpi.constants import BOM_SOAP, BOM_CUT_H, BOM_PACK_H, PRODUCTS, WORKSHOP


def render(ctx: ComputeCtx) -> None:
    i = ctx.inputs
    st.header(f"🏭 Planificare Productie – {i.luna}")

    c_left, c_right = st.columns(2)

    with c_left:
        st.subheader("BOM Efectiv per Unitate")
        bom_tbl = pd.DataFrame({
            "Element":          ["Sapun (kg/u)", "Ore Cutting/u", "Ore Packaging/u"],
            "Q1 Baza":          [f"{BOM_SOAP[0]:.2f}",  f"{BOM_CUT_H[0]:.3f}",  f"{BOM_PACK_H[0]:.3f}"],
            "Q2 Baza":          [f"{BOM_SOAP[1]:.2f}",  f"{BOM_CUT_H[1]:.3f}",  f"{BOM_PACK_H[1]:.3f}"],
            "Q3 Baza":          [f"{BOM_SOAP[2]:.2f}",  f"{BOM_CUT_H[2]:.3f}",  f"{BOM_PACK_H[2]:.3f}"],
            "Q ales":           [f"Q{ctx.q_soap+1}", f"Q{ctx.q_cut+1}", f"Q{ctx.q_pack+1}"],
            "Valoare aleasa":   [f"{BOM_SOAP[ctx.q_soap]:.2f}",   f"{BOM_CUT_H[ctx.q_cut]:.3f}",   f"{BOM_PACK_H[ctx.q_pack]:.3f}"],
            "Efectiv (cu ctrl)":[f"{ctx.eff_soap:.4f}",f"{ctx.eff_cut_h:.4f}",f"{ctx.eff_pack_h:.4f}"],
        })
        st.dataframe(bom_tbl, use_container_width=True, hide_index=True)

        ctrl_tbl = pd.DataFrame({
            "Parametru": ["Calitate aleasa", "Timp masini", "Consum sapun", "Scor calitate"],
            "Valoare":   [
                f"Q{i.q_idx + 1}",
                f"x{ctx.ctrl_time:.3f}",
                f"x{ctx.ctrl_mat:.3f}",
                f"{ctx.q_score:.1f}/100",
            ],
            "Efect": [
                ["Economica", "Standard", "Premium"][i.q_idx],
                f"+{(ctx.ctrl_time - 1) * 100:.0f}% fata de baza Q{i.q_idx + 1}",
                f"-{(1 - ctx.ctrl_mat) * 100:.0f}% fata de baza Q{i.q_idx + 1}",
                "Excelent" if ctx.q_score >= 80 else ("Bun" if ctx.q_score >= 60 else "Acceptabil"),
            ],
        })
        st.dataframe(ctrl_tbl, use_container_width=True, hide_index=True)

    with c_right:
        st.subheader("Utilizare Utilaje")

        def gc(v: float) -> str:
            if v < 80:   return "#3498db"
            if v <= 90:  return "#f39c12"
            if v <= 100: return "#27ae60"
            return "#e74c3c"

        fig_g = make_subplots(rows=1, cols=2, specs=[[{"type": "indicator"}, {"type": "indicator"}]])
        for ci, (lbl, val) in enumerate([
            (f"Cutting ({WORKSHOP['cutting']['machines']}m)",    ctx.cut_util),
            (f"Packaging ({WORKSHOP['packaging']['machines']}m)", ctx.pack_util),
        ]):
            fig_g.add_trace(go.Indicator(
                mode="gauge+number+delta", value=val,
                title={"text": lbl, "font": {"size": 12}},
                delta={"reference": 95},
                gauge={
                    "axis": {"range": [0, 120]},
                    "bar":  {"color": gc(val)},
                    "steps": [
                        {"range": [0,   80],  "color": "#ecf0f1"},
                        {"range": [80,  90],  "color": "#ffeaa7"},
                        {"range": [90,  100], "color": "#d4edda"},
                        {"range": [100, 120], "color": "#f8d7da"},
                    ],
                    "threshold": {"line": {"color": "red", "width": 4}, "thickness": 0.75, "value": 100},
                },
            ), row=1, col=ci + 1)
        fig_g.update_layout(
            height=260, margin=dict(t=20, b=5, l=5, r=5),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_g, use_container_width=True)

        h_df = pd.DataFrame({
            "Atelier":     ["Cutting", "Packaging"],
            "Ore Folosite": [f"{ctx.total_cut_h:,.1f}h",  f"{ctx.total_pack_h:,.1f}h"],
            "Disponibil":   [f"{ctx.max_cut_h:,.1f}h",    f"{ctx.max_pack_h:,.1f}h"],
            "Util. %":      [f"{ctx.cut_util:.2f}%",       f"{ctx.pack_util:.2f}%"],
            "Status": [
                "✅ OK" if 90 <= ctx.cut_util  <= 100 else ("⚠ Sub" if ctx.cut_util  < 90 else "🔴 Dep"),
                "✅ OK" if 90 <= ctx.pack_util <= 100 else ("⚠ Sub" if ctx.pack_util < 90 else "🔴 Dep"),
            ],
        })
        st.dataframe(h_df, use_container_width=True, hide_index=True)

    st.subheader("Plan Productie Detaliat")
    prod_rows = []
    for p, bom in PRODUCTS.items():
        has_soap = bom["soap_olive"] or bom["soap_lavender"]
        prod_rows.append({
            "Produs":       p,
            "Cantitate":    f"{i.prod_qty[p]:,}",
            "Sapun/u":      f"{ctx.eff_soap:.4f} kg" if has_soap else "-",
            "Ore Cut/u":    f"{ctx.eff_cut_h:.4f}h",
            "Ore Pack/u":   f"{ctx.eff_pack_h:.4f}h",
            "Tot Ore Cut":  f"{i.prod_qty[p] * ctx.eff_cut_h:,.1f}h",
            "Tot Ore Pack": f"{i.prod_qty[p] * ctx.eff_pack_h:,.1f}h",
            "Pret (€)":     f"{i.sell_price[p]:.2f}",
            "Revenue (€)":  f"{i.prod_qty[p] * i.sell_price[p]:,.0f}",
        })
    st.dataframe(pd.DataFrame(prod_rows), use_container_width=True, hide_index=True)

    if ctx.cut_util < 90 or ctx.pack_util < 90:
        low = min(
            ctx.cut_util  if ctx.cut_util  > 0 else 999,
            ctx.pack_util if ctx.pack_util > 0 else 999,
        )
        st.info(f"💡 Utilaje sub 90%. Mareste volumul cu ~{(90 / low - 1) * 100:.0f}% pentru eficienta optima.")
    elif ctx.cut_util > 100 or ctx.pack_util > 100:
        st.error("🔴 Capacitate depasita! Reduce cantitatile sau organizeaza schimburi extra.")
    else:
        st.success("✅ Utilizare in intervalul optim 90–100%.")
