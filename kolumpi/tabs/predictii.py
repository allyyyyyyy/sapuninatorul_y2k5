# -*- coding: utf-8 -*-
"""
tabs/predictii.py – Tab "🔮 Predictii"
Afiseaza predictiile pentru luna curenta si permite aplicarea lor in sidebar.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from kolumpi.constants import PRODUCTS
from kolumpi.history   import pending_breakdown


def render(predictions: dict, history: list) -> None:
    st.header("🔮 Predictii si Sugestii – Luna Curenta")

    n = predictions.get("months_available", 0)
    dq = predictions.get("data_quality", "insuficienta")

    # ── Status date ────────────────────────────────────────────────────────────
    if n == 0:
        st.warning(
            "Nu exista date istorice. Mergi la tab-ul **📅 Istoric** si introduce "
            "cel putin o luna pentru a activa predictiile."
        )
        return

    badge = {"buna": "✅ Buna", "limitata": "⚠ Limitata", "insuficienta": "❌ Insuficienta"}
    st.info(f"Predictii bazate pe **{n} luni** de date istorice. Calitate date: **{badge.get(dq, dq)}**")
    if n < 3:
        st.caption("Cu 3+ luni de date, predictiile devin semnificativ mai precise.")

    st.divider()

    # ── Tabel predictii per produs ─────────────────────────────────────────────
    st.subheader("Predictii per produs")
    prod_data = predictions.get("products", {})
    rows = []
    for p in PRODUCTS:
        d = prod_data.get(p, {})
        trend_pct = d.get("trend_pct", 0.0)
        trend_str = f"{trend_pct:+.1f}%/luna" if d.get("confidence") != "nula" else "—"
        arrow = "↑" if trend_pct > 2 else ("↓" if trend_pct < -2 else "→")
        rows.append({
            "Produs":             p,
            "Vanzari luna trec.": f"{d.get('last', 0):,} buc",
            "Vanzari estimate":   f"{d.get('pred', 0):,} buc",
            "Prod. sugerata":     f"{d.get('prod_suggested', 0):,} buc",
            "Pret sugerat":       f"€{d.get('price_suggested', 0.0):.2f}",
            "Trend":              f"{arrow} {trend_str}",
            "Incredere":          d.get("confidence", "nula"),
        })
    st.dataframe(pd.DataFrame(rows), width='stretch', hide_index=True)

    # ── Butoane aplicare ───────────────────────────────────────────────────────
    bc1, bc2 = st.columns(2)
    with bc1:
        if st.button("📋 Aplica cantitati productie", type="primary", width='stretch',
                     help="Completeaza sidebar-ul cu cantitatile de productie sugerate."):
            for p in PRODUCTS:
                d = prod_data.get(p, {})
                if d.get("prod_suggested", 0) > 0:
                    st.session_state[f"qty_{p}"] = d["prod_suggested"]
            st.success("Cantitati aplicate! Mergi in sidebar sa verifici.")
            st.rerun()
    with bc2:
        if st.button("💶 Aplica preturi sugerate", width='stretch',
                     help="Completeaza sidebar-ul cu preturile sugerate din istoricul anterior."):
            for p in PRODUCTS:
                d = prod_data.get(p, {})
                if d.get("price_suggested", 0.0) > 0:
                    st.session_state[f"sp_{p}"] = d["price_suggested"]
            st.success("Preturi aplicate! Mergi in sidebar sa verifici.")
            st.rerun()

    promo_sugg = predictions.get("promo_suggested", 0.0)
    if promo_sugg > 0:
        if st.button(f"📢 Aplica budget promotie sugerat (€{promo_sugg:,.0f})", width='stretch'):
            st.session_state["promo_budget"] = promo_sugg
            st.success("Budget promotie aplicat!")
            st.rerun()

    st.divider()

    # ── Trezorerie: incasari pendinte ─────────────────────────────────────────
    pending = predictions.get("pending_receivables", 0.0)
    st.subheader("Trezorerie – Incasari asteptate din luni anterioare")

    if pending > 0:
        st.metric("Total incasari pendinte", f"€{pending:,.2f}",
                  help="Suma ce va intra in contul tau in luna aceasta din vanzarile anterioare cu card.")
        breakdown = pending_breakdown(history)
        if breakdown:
            df_pend = pd.DataFrame(breakdown)
            df_pend["Revenue luna"] = df_pend["Revenue luna"].apply(lambda v: f"€{v:,.0f}")
            df_pend["% card"]       = df_pend["% card"].apply(lambda v: f"{v:.0f}%")
            df_pend["Suma"]         = df_pend["Suma"].apply(lambda v: f"€{v:,.0f}")
            st.dataframe(df_pend, width='stretch', hide_index=True)
    else:
        if n > 0:
            st.info("Nu exista incasari pendinte. Toti distribuitorii anteriori au platit cash (termen 0).")
        else:
            st.caption("Nu exista date istorice pentru calculul incasarilor pendinte.")

    st.divider()

    # ── Sugestii text ─────────────────────────────────────────────────────────
    suggestions = predictions.get("suggestions", [])
    if suggestions:
        st.subheader("Sugestii automate")
        for s in suggestions:
            st.markdown(f"- {s}")

    # ── Grafic trend vanzari ───────────────────────────────────────────────────
    if n >= 2 and history:
        st.divider()
        st.subheader("Evolutie vanzari vs. predictie")
        x_hist = [f"{r.get('luna','')} An{r.get('an',1)}" for r in history]
        x_pred = x_hist + ["Luna urmatoare (pred.)"]

        fig = go.Figure()
        for p in PRODUCTS:
            hist_vals = [r.get("sales_qty", {}).get(p, 0) for r in history]
            pred_val  = prod_data.get(p, {}).get("pred", 0)
            # Linie istorica
            fig.add_trace(go.Scatter(
                x=x_hist, y=hist_vals, name=p,
                mode="lines+markers", line=dict(width=2),
            ))
            # Punct predictie (linie punctata)
            fig.add_trace(go.Scatter(
                x=[x_hist[-1], "Luna urmatoare (pred.)"],
                y=[hist_vals[-1], pred_val],
                name=f"{p} pred.",
                mode="lines+markers",
                line=dict(dash="dot", width=1),
                marker=dict(symbol="diamond", size=8),
                showlegend=False,
            ))

        fig.update_layout(
            title="Vanzari istorice + predictie luna urmatoare",
            height=380,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            yaxis={"title": "Cantitate (buc)", "gridcolor": "rgba(128,128,128,0.2)"},
            legend={"orientation": "h", "y": -0.25},
        )
        st.plotly_chart(fig, width='stretch')
