# -*- coding: utf-8 -*-
"""
tabs/hr.py – Tab "👥 HR"
Editare salarii/conturi per categorie, rezumat departamente, simulare concedieri.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from kolumpi.compute import ComputeCtx
from kolumpi.constants import HR_BASE, PTAX


def render(ctx: ComputeCtx) -> None:
    i = ctx.inputs
    st.header(f"👥 Management HR – {i.luna}")
    st.info("Modificati valorile direct. Costurile se recalculeaza la fiecare schimbare.")

    hr_rows   = []
    dept_costs: dict = {}

    for cat, base in HR_BASE.items():
        with st.expander(f"👤 {cat}  |  {base['dept']}", expanded=False):
            hc1, hc2, hc3 = st.columns(3)
            # Folosim DOAR key= (fara value= si fara atribuire manuala la session_state)
            with hc1: st.number_input("Nr. Angajati",     min_value=0, key=f"hr_cnt_{cat}")
            with hc2: st.number_input("Salariu Brut (€)", min_value=0, key=f"hr_sal_{cat}")
            with hc3: st.number_input("Bonus Luna (€/p)", min_value=0, key=f"hr_bon_{cat}")

            cnt_  = st.session_state[f"hr_cnt_{cat}"]
            sal_  = st.session_state[f"hr_sal_{cat}"]
            bon_  = st.session_state[f"hr_bon_{cat}"]
            brut_ = cnt_ * sal_
            bon_t = cnt_ * bon_
            emp_  = brut_ * (1 + PTAX) + bon_t
            m1, m2, m3 = st.columns(3)
            m1.metric("Brut Total",      f"€{brut_:,}")
            m2.metric("Bonus Total",     f"€{bon_t:,}")
            m3.metric("Cost Angajator",  f"€{emp_:,.2f}")

        cnt__ = st.session_state[f"hr_cnt_{cat}"]
        sal__ = st.session_state[f"hr_sal_{cat}"]
        bon__ = st.session_state[f"hr_bon_{cat}"]
        emp__ = cnt__ * sal__ * (1 + PTAX) + cnt__ * bon__
        hr_rows.append({
            "Categorie":     cat,
            "Ang.":          cnt__,
            "Salariu/p":     sal__,
            "Brut Total":    f"€{cnt__ * sal__:,}",
            "Bonus":         f"€{cnt__ * bon__:,}",
            "Contrib.50%":   f"€{cnt__ * sal__ * PTAX:,.0f}",
            "Cost Angajator": f"€{emp__:,.2f}",
        })
        dept_costs[base["dept"]] = dept_costs.get(base["dept"], 0) + emp__

    st.subheader("Rezumat")
    st.dataframe(pd.DataFrame(hr_rows), use_container_width=True, hide_index=True)

    hh1, hh2 = st.columns(2)
    with hh1:
        dept_df = pd.DataFrame([
            {"Departament": d, "Cost (€)": f"€{v:,.2f}", "% Total": f"{v / ctx.hr_cost * 100:.1f}%"}
            for d, v in dept_costs.items()
        ])
        st.dataframe(dept_df, use_container_width=True, hide_index=True)
        st.metric("Total Angajati",                ctx.total_emp)
        st.metric("Total Brut Salarii",            f"€{ctx.hr_brut:,}")
        st.metric("Cost Total Angajator (cu 50%)", f"€{ctx.hr_cost:,.2f}")
    with hh2:
        fig_hr = go.Figure(go.Pie(
            labels=list(dept_costs.keys()), values=list(dept_costs.values()),
            hole=0.4, textinfo="label+percent",
        ))
        fig_hr.update_layout(
            title="Costuri HR / Departament", height=300,
            paper_bgcolor="rgba(0,0,0,0)", showlegend=False,
        )
        st.plotly_chart(fig_hr, use_container_width=True)

    st.divider()
    st.subheader("Simulare Concedieri")
    avg_sal = ctx.hr_brut / ctx.total_emp if ctx.total_emp > 0 else 0
    fire_n  = st.number_input("Nr. angajati de concediat (simulare)", min_value=0, value=0, key="fire_n")
    if fire_n > 0:
        sev   = fire_n * avg_sal * 3
        sav_m = fire_n * avg_sal * (1 + PTAX)
        pb    = sev / sav_m if sav_m > 0 else 0
        s1, s2, s3 = st.columns(3)
        s1.metric("Cost Concediere (3 luni)", f"€{sev:,.2f}")
        s2.metric("Economie Lunara Dupa",      f"€{sav_m:,.2f}")
        s3.metric("Recuperare Cost",           f"{pb:.1f} luni")
