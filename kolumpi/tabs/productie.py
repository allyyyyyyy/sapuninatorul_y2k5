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

_Q_LABEL = ["Economica", "Standard", "Premium"]


def render(ctx: ComputeCtx) -> None:
    i = ctx.inputs
    st.header(f"🏭 Planificare Productie – {i.luna}")

    c_left, c_right = st.columns(2)

    with c_left:
        st.subheader("BOM Efectiv per Unitate")
        bom_tbl = pd.DataFrame({
            "Element":           ["Sapun (kg/u)", "Ore Cutting/u", "Ore Packaging/u"],
            "Q ales":            [f"Q{ctx.q_soap+1} – {_Q_LABEL[ctx.q_soap]}",
                                  f"Q{ctx.q_cut+1} – {_Q_LABEL[ctx.q_cut]}",
                                  f"Q{ctx.q_pack+1} – {_Q_LABEL[ctx.q_pack]}"],
            "Valoare baza":      [f"{BOM_SOAP[ctx.q_soap]:.2f} kg",
                                  f"{BOM_CUT_H[ctx.q_cut]:.3f} h",
                                  f"{BOM_PACK_H[ctx.q_pack]:.3f} h"],
            "Efectiv (cu ctrl)": [f"{ctx.eff_soap:.4f} kg",
                                  f"{ctx.eff_cut_h:.4f} h",
                                  f"{ctx.eff_pack_h:.4f} h"],
        })
        st.dataframe(bom_tbl, width='stretch', hide_index=True)

        ctrl_tbl = pd.DataFrame({
            "Parametru": ["Control aplicat", "Factor timp masini", "Factor consum sapun", "Scor calitate"],
            "Valoare": [
                f"{i.ctrl}%",
                f"×{ctx.ctrl_time:.3f}  (+{(ctx.ctrl_time - 1) * 100:.0f}% ore)",
                f"×{ctx.ctrl_mat:.3f}  (-{(1 - ctx.ctrl_mat) * 100:.0f}% consum)",
                f"{ctx.q_score:.1f} / 100",
            ],
            "Status": [
                "Ridicat" if i.ctrl >= 70 else ("Mediu" if i.ctrl >= 40 else "Scazut"),
                "Mai lent" if ctx.ctrl_time > 1 else "Baza",
                "Mai eficient" if ctx.ctrl_mat < 1 else "Baza",
                "Excelent" if ctx.q_score >= 80 else ("Bun" if ctx.q_score >= 60 else "Acceptabil"),
            ],
        })
        st.dataframe(ctrl_tbl, width='stretch', hide_index=True)

    with c_right:
        st.subheader("Utilizare Utilaje")

        def gc(v: float) -> str:
            if v < 80:   return "#3498db"
            if v <= 90:  return "#f39c12"
            if v <= 100: return "#27ae60"
            return "#e74c3c"

        fig_g = make_subplots(rows=1, cols=2, specs=[[{"type": "indicator"}, {"type": "indicator"}]])
        for ci, (lbl, val) in enumerate([
            (f"Cutting ({WORKSHOP['cutting']['machines']} masini)",    ctx.cut_util),
            (f"Packaging ({WORKSHOP['packaging']['machines']} masini)", ctx.pack_util),
        ]):
            fig_g.add_trace(go.Indicator(
                mode="gauge+number+delta", value=val,
                title={"text": lbl, "font": {"size": 12}},
                delta={"reference": 95},
                number={"suffix": "%"},
                gauge={
                    "axis": {"range": [0, 120]},
                    "bar":  {"color": gc(val)},
                    "steps": [
                        {"range": [0,   80],  "color": "rgba(52,152,219,0.15)"},
                        {"range": [80,  90],  "color": "rgba(243,156,18,0.15)"},
                        {"range": [90,  100], "color": "rgba(39,174,96,0.15)"},
                        {"range": [100, 120], "color": "rgba(231,76,60,0.15)"},
                    ],
                    "threshold": {"line": {"color": "#e74c3c", "width": 3}, "thickness": 0.75, "value": 100},
                },
            ), row=1, col=ci + 1)
        fig_g.update_layout(
            height=260, margin=dict(t=20, b=5, l=5, r=5),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_g, width='stretch')

        h_df = pd.DataFrame({
            "Atelier":      ["Cutting", "Packaging"],
            "Ore Folosite": [f"{ctx.total_cut_h:,.1f}h",  f"{ctx.total_pack_h:,.1f}h"],
            "Disponibil":   [f"{ctx.max_cut_h:,.1f}h",    f"{ctx.max_pack_h:,.1f}h"],
            "Util. %":      [f"{ctx.cut_util:.1f}%",       f"{ctx.pack_util:.1f}%"],
            "Status": [
                "✅ Optim" if 90 <= ctx.cut_util  <= 100 else ("⚠ Sub 90%" if ctx.cut_util  < 90 else "🔴 Depasit"),
                "✅ Optim" if 90 <= ctx.pack_util <= 100 else ("⚠ Sub 90%" if ctx.pack_util < 90 else "🔴 Depasit"),
            ],
        })
        st.dataframe(h_df, width='stretch', hide_index=True)

    st.subheader("Plan Productie Detaliat")
    prod_rows = []
    for p, bom in PRODUCTS.items():
        has_soap = bom["soap_olive"] or bom["soap_lavender"]
        prod_rows.append({
            "Produs":       p,
            "Cant. (buc)":  f"{i.prod_qty[p]:,}",
            "Sapun/u":      f"{ctx.eff_soap:.4f} kg" if has_soap else "—",
            "Cut/u (h)":    f"{ctx.eff_cut_h:.4f}",
            "Pack/u (h)":   f"{ctx.eff_pack_h:.4f}",
            "Ore Cut tot.": f"{i.prod_qty[p] * ctx.eff_cut_h:,.1f}",
            "Ore Pack tot.":f"{i.prod_qty[p] * ctx.eff_pack_h:,.1f}",
            "Pret (€)":     f"{i.sell_price[p]:.2f}",
            "Revenue (€)":  f"{i.prod_qty[p] * i.sell_price[p]:,.0f}",
        })
    st.dataframe(pd.DataFrame(prod_rows), width='stretch', hide_index=True)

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
