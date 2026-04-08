# -*- coding: utf-8 -*-
"""
tabs/solver.py - Tab "🔧 Solver / Optimizare"

Gaseste cantitatile optime de productie si calitatea optima pentru
a maximiza profitul sau a atinge un target de revenue.

Algoritm:
  - Enumera toate 27 combinatii de calitate (q_soap, q_cut, q_pack in {0,1,2})
  - Pentru fiecare combinatie calculeaza capacitatea maxima si costurile variabile
  - LP simplu: toate produsele au acelasi consum de ore/unitate => constraint total unitati
  - Solutia optima: sortare dupa marja contributie, alocare greedy
"""

import math
from itertools import product as iproduct
from typing import Dict, List, Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from kolumpi.compute import ComputeCtx
from kolumpi.constants import (
    BOM_SOAP, BOM_CUT_H, BOM_PACK_H,
    PRODUCTS, SUP_MP, SUP_PKG, WORKSHOP,
)

_PKG_MATS = ["plastic_case", "carton_case", "plastic_bags", "boxes"]


# ── Functii ajutatoare ────────────────────────────────────────────────────────

def _best_mp_solver(q: int) -> str:
    cA = SUP_MP["Fragan A"]["soap_olive"][q] + SUP_MP["Fragan A"]["soap_lavender"][q]
    cB = SUP_MP["Fragan B"]["soap_olive"][q] + SUP_MP["Fragan B"]["soap_lavender"][q]
    return "Fragan A" if cA <= cB else "Fragan B"


def _best_pkg_solver(q: int) -> str:
    cA = sum(SUP_PKG["Packa A"][m][q] for m in _PKG_MATS)
    cB = sum(SUP_PKG["Packa B"][m][q] for m in _PKG_MATS)
    return "Packa A" if cA <= cB else "Packa B"


def _solve_combo(
    q_soap: int, q_cut: int, q_pack: int,
    ctrl: int,
    prices: Dict[str, float],
    mp_sup: str, pkg_sup: str,
    target_rev: float,
) -> Optional[Dict]:
    """
    Rezolva LP-ul pentru o combinatie de calitate data.
    Returneaza None daca targetul nu e atingibil cu capacitatea disponibila.
    """
    # BOM efectiv
    ctrl_time  = 1.0 + (ctrl / 100) * 0.50
    ctrl_mat   = 1.0 - (ctrl / 100) * 0.20
    eff_soap   = BOM_SOAP[q_soap]   * ctrl_mat
    eff_cut_h  = BOM_CUT_H[q_cut]  * ctrl_time
    eff_pack_h = BOM_PACK_H[q_pack] * ctrl_time

    if eff_cut_h <= 0 or eff_pack_h <= 0:
        return None

    # Capacitate maxima (unitati totale)
    max_cut_h  = WORKSHOP["cutting"]["machines"]   * WORKSHOP["cutting"]["hours_year"]   / 12
    max_pack_h = WORKSHOP["packaging"]["machines"] * WORKSHOP["packaging"]["hours_year"] / 12
    max_units  = min(max_cut_h / eff_cut_h, max_pack_h / eff_pack_h)

    # Preturile materiilor prime
    soap_olive_p    = SUP_MP[mp_sup]["soap_olive"][q_soap]
    soap_lavender_p = SUP_MP[mp_sup]["soap_lavender"][q_soap]
    pkg_p = {m: SUP_PKG[pkg_sup][m][q_pack] for m in _PKG_MATS}

    # Cost variabil masini per unitate (comun tuturor produselor)
    var_mach = (
        eff_cut_h  * 60 * WORKSHOP["cutting"]["var_min"] +
        eff_pack_h * 60 * WORKSHOP["packaging"]["var_min"]
    )

    # Cost variabil material + masini per unitate, per produs
    prod_var: Dict[str, float] = {}
    prod_margin: Dict[str, float] = {}
    for p, bom in PRODUCTS.items():
        c_soap = (bom["soap_olive"]    * eff_soap * soap_olive_p +
                  bom["soap_lavender"] * eff_soap * soap_lavender_p)
        c_pkg  = sum(bom[m] * pkg_p[m] for m in _PKG_MATS)
        c_var  = c_soap + c_pkg + var_mach
        prod_var[p]    = c_var
        prod_margin[p] = prices[p] - c_var

    # Verificare fezabilitate pentru target
    max_price   = max(prices.values()) if prices else 0.0
    max_revenue = max_units * max_price
    if target_rev > 0 and max_revenue < target_rev:
        return None  # infezabil

    # ── Alocare cantitati ─────────────────────────────────────────────────────
    qtys: Dict[str, float] = {p: 0.0 for p in PRODUCTS}

    if target_rev <= 0:
        # Maximizare profit: toate unitatile la produsul cu marja maxima
        best_p = max(prod_margin, key=prod_margin.get)
        qtys[best_p] = max_units
    else:
        # Pas 1: atinge targetul de revenue cu minim de unitati (cele mai scumpe produse)
        sorted_by_price  = sorted(PRODUCTS.keys(), key=lambda p: prices[p], reverse=True)
        sorted_by_margin = sorted(PRODUCTS.keys(), key=lambda p: prod_margin[p], reverse=True)

        rem_target   = target_rev
        rem_capacity = max_units

        for p in sorted_by_price:
            if rem_target <= 0 or rem_capacity <= 0:
                break
            if prices[p] <= 0:
                continue
            units_needed = rem_target / prices[p]
            alloc = min(units_needed, rem_capacity)
            qtys[p]      += alloc
            rem_target   -= alloc * prices[p]
            rem_capacity -= alloc

        # Pas 2: capacitate ramasa -> cel mai profitabil produs
        for p in sorted_by_margin:
            if rem_capacity <= 0:
                break
            qtys[p]      += rem_capacity
            rem_capacity  = 0

    # Rotunjire la intregi
    int_qtys: Dict[str, int] = {p: int(math.floor(qtys[p])) for p in PRODUCTS}
    total_units = sum(int_qtys.values())

    # Calcule finale
    revenue      = sum(int_qtys[p] * prices[p] for p in PRODUCTS)
    total_c_var  = sum(int_qtys[p] * prod_var[p] for p in PRODUCTS)
    gross_profit = revenue - total_c_var

    # Costuri fixe atelier (fara HR, fara credit - sunt independente de cantitate)
    c_fix = sum(
        WORKSHOP[key]["fixed_m"] +
        WORKSHOP[key]["maint_pm"] * WORKSHOP[key]["machines"] +
        WORKSHOP[key]["depr_pm"]  * WORKSHOP[key]["machines"]
        for key in ["cutting", "packaging"]
    )
    ebitda_ex_hr = gross_profit - c_fix

    cut_util  = total_units * eff_cut_h  / max_cut_h  * 100 if max_cut_h  > 0 else 0.0
    pack_util = total_units * eff_pack_h / max_pack_h * 100 if max_pack_h > 0 else 0.0
    q_avg     = (q_soap + q_cut + q_pack) / 3
    q_score   = ((q_avg + 1) / 3) * 100 * 0.6 + ctrl * 0.4

    return {
        "q_soap": q_soap, "q_cut": q_cut, "q_pack": q_pack,
        "label":         f"Q{q_soap+1}soap / Q{q_cut+1}cut / Q{q_pack+1}pkg",
        "mp_sup":        mp_sup,
        "pkg_sup":       pkg_sup,
        "qtys":          int_qtys,
        "total_units":   total_units,
        "max_units":     int(max_units),
        "revenue":       revenue,
        "total_c_var":   total_c_var,
        "gross_profit":  gross_profit,
        "ebitda_ex_hr":  ebitda_ex_hr,
        "cut_util":      cut_util,
        "pack_util":     pack_util,
        "q_score":       q_score,
        "eff_soap":      eff_soap,
        "eff_cut_h":     eff_cut_h,
        "eff_pack_h":    eff_pack_h,
        "prod_margin":   prod_margin,
    }


# ── Render ────────────────────────────────────────────────────────────────────

def render(ctx: ComputeCtx) -> None:
    i = ctx.inputs
    st.header(f"🔧 Solver / Optimizare Productie — {i.luna}")
    st.info(
        "Solverul evalueaza toate **27 combinatii de calitate** (Sapun × Cutting × Packaging) "
        "si gaseste cea mai profitabila configuratie. "
        "Preturile de vanzare sunt cele setate in sidebar."
    )

    # ── Parametri solver ──────────────────────────────────────────────────────
    st.subheader("Parametri")
    sc1, sc2 = st.columns([2, 1])
    with sc1:
        target_rev = st.number_input(
            "Target Revenue lunar (EUR)  — lasa 0 pentru maximizare profit",
            min_value=0.0, step=5000.0, format="%.0f",
            key="sol_target_rev",
        )
    with sc2:
        st.metric("Revenue curent (sidebar)", f"€{ctx.revenue:,.0f}")
        st.metric("Profit Net curent",        f"€{ctx.net_profit:,.0f}")

    sf1, sf2 = st.columns(2)
    with sf1:
        sol_mp_sup  = st.selectbox(
            "Furnizor MP (solver)",
            ["Auto-Optim", "Fragan A", "Fragan B"],
            key="sol_mp_sup",
        )
    with sf2:
        sol_pkg_sup = st.selectbox(
            "Furnizor Ambalaje (solver)",
            ["Auto-Optim", "Packa A", "Packa B"],
            key="sol_pkg_sup",
        )

    run_btn = st.button(
        "🚀  Ruleaza Solver — evalueaza toate 27 combinatii de calitate",
        use_container_width=True,
        key="btn_solver",
    )

    if run_btn:
        prices = dict(i.sell_price)
        ctrl   = i.ctrl
        results: List[Dict] = []

        for q_s, q_c, q_p in iproduct(range(3), repeat=3):
            mp_s  = _best_mp_solver(q_s)  if sol_mp_sup  == "Auto-Optim" else sol_mp_sup
            pkg_s = _best_pkg_solver(q_p) if sol_pkg_sup == "Auto-Optim" else sol_pkg_sup

            res = _solve_combo(q_s, q_c, q_p, ctrl, prices, mp_s, pkg_s, float(target_rev))
            if res is not None:
                results.append(res)

        # Sortare dupa profit brut descendent
        results.sort(key=lambda x: x["gross_profit"], reverse=True)
        st.session_state["_solver_results"] = results
        st.session_state["_solver_ran"]     = True

    # ── Afisare rezultate ─────────────────────────────────────────────────────
    results: List[Dict] = st.session_state.get("_solver_results", [])
    ran     = st.session_state.get("_solver_ran", False)

    if ran and not results:
        st.error(
            "Nicio combinatie de calitate nu poate atinge targetul de revenue "
            "cu capacitatea disponibila. Incearca un target mai mic."
        )
        return

    if not results:
        st.caption("Apasa **Ruleaza Solver** pentru a vedea rezultatele.")
        return

    best = results[0]
    n_fez = len(results)

    st.success(
        f"**{n_fez}/27** combinatii fezabile. "
        f"Solutia optima: **{best['label']}** — "
        f"Profit Brut: **€{best['gross_profit']:,.0f}**"
    )

    # ── KPI-uri solutie optima ────────────────────────────────────────────────
    st.subheader(f"Solutia Optima: {best['label']}")
    bm1, bm2, bm3, bm4, bm5 = st.columns(5)
    bm1.metric("Revenue",       f"€{best['revenue']:,.0f}")
    bm2.metric("Profit Brut",   f"€{best['gross_profit']:,.0f}")
    bm3.metric("Cutting util.", f"{best['cut_util']:.1f}%",
               "✅ Optim" if 90 <= best["cut_util"] <= 100 else
               ("⚠ Sub 90%" if best["cut_util"] < 90 else "🔴 Depasit"))
    bm4.metric("Packaging util.", f"{best['pack_util']:.1f}%",
               "✅ Optim" if 90 <= best["pack_util"] <= 100 else
               ("⚠ Sub 90%" if best["pack_util"] < 90 else "🔴 Depasit"))
    bm5.metric("Scor Calitate", f"{best['q_score']:.0f}/100")

    # Cantitati recomandate
    st.markdown("**Cantitati recomandate:**")
    qty_rows = []
    for p, qty in best["qtys"].items():
        if qty > 0:
            margin = best["prod_margin"].get(p, 0)
            qty_rows.append({
                "Produs":         p,
                "Cantitate (buc)": f"{qty:,}",
                "Revenue (€)":    f"€{qty * i.sell_price[p]:,.0f}",
                "Marja Unit. (€)": f"€{margin:.3f}",
                "Profit Mat. (€)": f"€{qty * margin:,.0f}",
            })
    if qty_rows:
        st.dataframe(pd.DataFrame(qty_rows), use_container_width=True, hide_index=True)

    st.info(
        f"**Recomandare calitate:** Sapun **Q{best['q_soap']+1}**, "
        f"Cutting **Q{best['q_cut']+1}**, Packaging **Q{best['q_pack']+1}**  "
        f"| Furnizor MP: **{best['mp_sup']}**  "
        f"| Furnizor PKG: **{best['pkg_sup']}**"
    )

    st.divider()

    # ── Tabel comparativ top 10 ───────────────────────────────────────────────
    st.subheader("Toate Scenariile Fezabile (top 10 dupa Profit Brut)")
    tbl = []
    for r in results[:10]:
        tbl.append({
            "Calitate (Soap/Cut/Pkg)": r["label"],
            "Revenue (€)":            f"€{r['revenue']:,.0f}",
            "Cost Var. (€)":          f"€{r['total_c_var']:,.0f}",
            "Profit Brut (€)":        f"€{r['gross_profit']:,.0f}",
            "EBITDA ex-HR (€)":       f"€{r['ebitda_ex_hr']:,.0f}",
            "Cutting %":              f"{r['cut_util']:.1f}%",
            "Packaging %":            f"{r['pack_util']:.1f}%",
            "Scor Calitate":          f"{r['q_score']:.0f}/100",
            "Unitati":                f"{r['total_units']:,}",
        })
    st.dataframe(pd.DataFrame(tbl), use_container_width=True, hide_index=True)

    # ── Grafic comparativ ─────────────────────────────────────────────────────
    if len(results) >= 2:
        top_n   = results[:min(12, len(results))]
        labels  = [r["label"] for r in top_n]
        profits = [r["gross_profit"] for r in top_n]
        colors  = ["#ffd700" if r is best else "#4a9eff" for r in top_n]

        fig = go.Figure(go.Bar(
            x=labels, y=profits,
            marker_color=colors,
            text=[f"€{p:,.0f}" for p in profits],
            textposition="outside",
            textfont=dict(size=10),
        ))
        fig.update_layout(
            title="Profit Brut per Combinatie Calitate (galben = optim)",
            xaxis_title="Combinatie Calitate",
            yaxis_title="Profit Brut (€)",
            height=420,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(tickangle=-35),
        )
        st.plotly_chart(fig, use_container_width=True)

    # ── Scatter: Calitate vs Profit ───────────────────────────────────────────
    if len(results) >= 3:
        fig2 = go.Figure(go.Scatter(
            x=[r["q_score"]       for r in results],
            y=[r["gross_profit"]  for r in results],
            mode="markers+text",
            text=[r["label"] for r in results],
            textposition="top center",
            textfont=dict(size=9),
            marker=dict(
                size=10,
                color=[r["gross_profit"] for r in results],
                colorscale="Viridis",
                showscale=True,
                colorbar=dict(title="Profit Brut (€)"),
            ),
        ))
        fig2.update_layout(
            title="Scor Calitate vs Profit Brut (toate combinatiile fezabile)",
            xaxis_title="Scor Calitate (/100)",
            yaxis_title="Profit Brut (€)",
            height=400,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig2, use_container_width=True)
