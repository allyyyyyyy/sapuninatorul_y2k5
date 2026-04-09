# -*- coding: utf-8 -*-
"""
tabs/pnl.py – Tab "💰 P&L"
Cascada venituri-cheltuieli, tabel detaliat P&L, break-even, structura costuri.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from kolumpi.compute import ComputeCtx


def render(ctx: ComputeCtx) -> None:
    i = ctx.inputs
    st.header(f"💰 Cont de Profit si Pierdere – {i.luna}")

    # ── Cascada Waterfall ─────────────────────────────────────────────────────
    wf_labels = ["Revenue", "Mat. Prime", "Ambalaje", "Transport", "Atelier",
                 "HR", "Amortizare", "Finantare", "Impozit", "Profit Net"]
    atelier_v = -(ctx.cw["fix"] + ctx.cw["mnt"] + ctx.cw["var"] +
                  ctx.pw["fix"] + ctx.pw["mnt"] + ctx.pw["var"])
    fin_net   = -(ctx.int_exp + ctx.od_int - ctx.sav_income)
    wf_vals   = [ctx.revenue, -ctx.mp_cost, -ctx.pkg_cost, -ctx.transport_total,
                 atelier_v, -ctx.hr_cost, -ctx.depr_total, fin_net, -ctx.income_tax, ctx.net_profit]

    fig_wf = go.Figure(go.Waterfall(
        orientation="v",
        measure=["absolute"] + ["relative"] * (len(wf_labels) - 2) + ["total"],
        x=wf_labels, y=wf_vals,
        connector={"line": {"color": "rgba(100,100,100,0.4)"}},
        decreasing={"marker": {"color": "#e74c3c"}},
        increasing={"marker": {"color": "#27ae60"}},
        totals={"marker": {"color": "#2980b9" if ctx.net_profit >= 0 else "#e74c3c"}},
        text=[f"€{v:,.0f}" for v in wf_vals],
        textposition="outside",
    ))
    fig_wf.update_layout(
        title=f"Cascada P&L – {i.luna}", height=400,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        yaxis={"gridcolor": "rgba(128,128,128,0.2)"}, font={"size": 11},
    )
    st.plotly_chart(fig_wf, width='stretch')

    # ── Tabel P&L + KPI ───────────────────────────────────────────────────────
    pl1, pl2 = st.columns([3, 2])

    def pct(v: float) -> float:
        return v / ctx.revenue * 100 if ctx.revenue > 0 else 0.0

    with pl1:
        def _style_pct(v):
            if not isinstance(v, (int, float)):
                return ""
            if v >= 25:  return "background-color:#1a7a3a;color:white"
            if v >= 10:  return "background-color:#7a6a1a;color:white"
            return "background-color:#7a1a1a;color:white"

        pnl_data = [
            {"Indicator": "Revenue",                     "Euro": ctx.revenue,          "% Rev": 100.0},
            {"Indicator": "  – Materii Prime",           "Euro": -ctx.mp_cost,         "% Rev": pct(-ctx.mp_cost)},
            {"Indicator": "  – Ambalaje",                "Euro": -ctx.pkg_cost,        "% Rev": pct(-ctx.pkg_cost)},
            {"Indicator": "  – Transport",               "Euro": -ctx.transport_total, "% Rev": pct(-ctx.transport_total)},
            {"Indicator": "= MARJA BRUTA",               "Euro": ctx.gross_margin,     "% Rev": ctx.gm_pct},
            {"Indicator": "  – Atelier fix+mentenanta",  "Euro": -(ctx.cw["fix"] + ctx.cw["mnt"] + ctx.pw["fix"] + ctx.pw["mnt"]), "% Rev": 0.0},
            {"Indicator": "  – Atelier variabil",        "Euro": -(ctx.cw["var"] + ctx.pw["var"]), "% Rev": pct(-(ctx.cw["var"] + ctx.pw["var"]))},
            {"Indicator": "  – HR (brut+50% contrib)",   "Euro": -ctx.hr_cost,         "% Rev": pct(-ctx.hr_cost)},
            {"Indicator": "  – Promovare",               "Euro": -ctx.promo_cost,      "% Rev": pct(-ctx.promo_cost)},
            {"Indicator": "= EBITDA",                    "Euro": ctx.ebitda,           "% Rev": pct(ctx.ebitda)},
            {"Indicator": "  – Amortizare",              "Euro": -ctx.depr_total,      "% Rev": 0.0},
            {"Indicator": "= EBIT",                      "Euro": ctx.ebit,             "% Rev": pct(ctx.ebit)},
            {"Indicator": "  – Dobanda+Asig. Credit",    "Euro": -ctx.int_exp,         "% Rev": 0.0},
            {"Indicator": "  – Dobanda Overdraft",       "Euro": -ctx.od_int,          "% Rev": 0.0},
            {"Indicator": "  + Venituri Economii (2%)",  "Euro": ctx.sav_income,       "% Rev": 0.0},
            {"Indicator": "= EBT",                       "Euro": ctx.ebt,              "% Rev": pct(ctx.ebt)},
            {"Indicator": "  – Impozit Profit (25%)",    "Euro": -ctx.income_tax,      "% Rev": 0.0},
            {"Indicator": "= PROFIT NET",                "Euro": ctx.net_profit,       "% Rev": ctx.net_pct},
        ]
        pnl_df = pd.DataFrame(pnl_data)
        st.dataframe(
            pnl_df.style.map(_style_pct, subset=["% Rev"]).format({"Euro": "€{:,.2f}", "% Rev": "{:.1f}%"}),
            width='stretch', hide_index=True,
        )

    with pl2:
        st.subheader("KPI")
        bm = (ctx.revenue - ctx.breakeven) / ctx.revenue * 100 if ctx.revenue > 0 else 0
        st.metric("Marja Bruta %",    f"{ctx.gm_pct:.1f}%")
        st.metric("EBITDA %",         f"{pct(ctx.ebitda):.1f}%")
        st.metric("EBIT %",           f"{pct(ctx.ebit):.1f}%")
        st.metric("Profit Net %",     f"{ctx.net_pct:.1f}%")
        st.metric("Break-even",       f"€{ctx.breakeven:,.0f}")
        st.metric("Marja fata de BE", f"{bm:.1f}%", "OK" if bm > 15 else "Risc")

        rev_r = np.linspace(0, max(ctx.revenue * 1.5, ctx.breakeven * 1.5), 100)
        fig_be = go.Figure()
        fig_be.add_trace(go.Scatter(x=rev_r, y=rev_r, name="Revenue",
                                    line=dict(color="#27ae60", width=2)))
        fig_be.add_trace(go.Scatter(x=rev_r, y=ctx.fixed_tot + rev_r * ctx.var_ratio,
                                    name="Cost Total", line=dict(color="#e74c3c", width=2)))
        fig_be.add_vline(x=ctx.breakeven, line_dash="dash", line_color="orange",
                         annotation_text=f"BE:€{ctx.breakeven:,.0f}")
        fig_be.update_layout(
            title="Break-even", height=280,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            showlegend=True, font={"size": 9},
        )
        st.plotly_chart(fig_be, width='stretch')

        cost_lbl = ["MP", "Ambalaje", "Transp.", "Atelier Var", "Atelier Fix", "HR", "Promovare", "Amortizare", "Finantare"]
        cost_val = [
            ctx.mp_cost, ctx.pkg_cost, ctx.transport_total,
            ctx.cw["var"] + ctx.pw["var"],
            ctx.cw["fix"] + ctx.cw["mnt"] + ctx.pw["fix"] + ctx.pw["mnt"],
            ctx.hr_cost, ctx.promo_cost, ctx.depr_total, ctx.int_exp,
        ]
        fig_pie = go.Figure(go.Pie(labels=cost_lbl, values=cost_val, hole=0.4, textinfo="label+percent"))
        fig_pie.update_layout(
            height=280, paper_bgcolor="rgba(0,0,0,0)", showlegend=False,
            margin=dict(t=10, b=10, l=10, r=10),
        )
        st.plotly_chart(fig_pie, width='stretch')
