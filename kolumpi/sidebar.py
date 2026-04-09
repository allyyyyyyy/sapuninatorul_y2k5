# -*- coding: utf-8 -*-
"""
sidebar.py - Bara laterala Streamlit.
render_sidebar() afiseaza toate controalele si returneaza un SidebarInputs.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict

import streamlit as st

from kolumpi.constants import MONTHS, PRODUCTS, DEF_PROD, DEF_PRICE
from kolumpi.state   import SAVE_KEYS
from kolumpi         import storage


@dataclass
class SidebarInputs:
    """Toate valorile citite din sidebar."""
    luna:         str
    ctrl:         int
    q_soap:       int
    q_cut:        int
    q_pack:       int
    prod_qty:     Dict[str, int]
    sell_price:   Dict[str, float]
    mp_choice:    str
    pkg_choice:   str
    safety_days:  int
    work_days:    int
    promo_budget: float
    distributors: list   # [{name, pct (0-1.0), terms (0-3)}, ...]


_TERMS_LABEL = {0: "Cash (instant)", 1: "Card 1 luna", 2: "Card 2 luni", 3: "Card 3 luni"}
_Q_OPTS = ["Q1 – Economic", "Q2 – Standard", "Q3 – Premium"]


def render_sidebar() -> SidebarInputs:
    """Randeaza sidebar-ul si returneaza valorile selectate."""
    with st.sidebar:

        st.markdown("## 🏭 Kolumpi")
        luna = st.selectbox("📅 Luna planificata", MONTHS, key="luna")
        st.divider()

        # ── Productie (mereu vizibil) ─────────────────────────────────────────
        st.markdown("### Cantitati productie (buc/luna)")
        prod_qty: Dict[str, int] = {}
        cols_p = st.columns(2)
        for idx, p in enumerate(PRODUCTS):
            with cols_p[idx % 2]:
                prod_qty[p] = st.number_input(p, min_value=0, step=100, key=f"qty_{p}")

        st.markdown("### Preturi vanzare (EUR/buc)")
        sell_price: Dict[str, float] = {}
        cols_s = st.columns(2)
        for idx, p in enumerate(PRODUCTS):
            with cols_s[idx % 2]:
                sell_price[p] = st.number_input(
                    f"€ {p}", min_value=0.0, step=0.10, format="%.2f", key=f"sp_{p}"
                )

        st.divider()

        # ── Calitate & Control ────────────────────────────────────────────────
        with st.expander("⚙ Calitate & Control", expanded=False):
            st.slider(
                "Nivel Control (0–100)", 0, 100, key="ctrl",
                help="+50% timp masini la ctrl=100 | –20% consum sapun la ctrl=100",
            )
            st.caption("Calitate per element BOM (independent):")
            cq1, cq2, cq3 = st.columns(3)
            with cq1:
                st.selectbox("Sapun", _Q_OPTS, key="q_sel_soap")
            with cq2:
                st.selectbox("Cut",   _Q_OPTS, key="q_sel_cut")
            with cq3:
                st.selectbox("Pack",  _Q_OPTS, key="q_sel_pack")

        # ── Distributie & Promovare ───────────────────────────────────────────
        with st.expander("📢 Distributie & Promovare", expanded=False):
            st.number_input(
                "Budget Promovare (EUR/luna)", min_value=0.0, step=100.0, format="%.0f",
                key="promo_budget",
            )
            st.caption("Distribuitor 1")
            d1c1, d1c2, d1c3 = st.columns([2, 1, 2])
            with d1c1:
                st.text_input("Denumire", key="dist1_name")
            with d1c2:
                st.number_input("% vanzari", min_value=0, max_value=100,
                                step=5, key="dist1_pct")
            with d1c3:
                st.selectbox("Termen", list(_TERMS_LABEL.keys()),
                             format_func=lambda x: _TERMS_LABEL[x], key="dist1_terms")

            st.caption("Distribuitor 2 (optional)")
            st.checkbox("Activ", key="dist2_enabled")
            if st.session_state.get("dist2_enabled", False):
                d2c1, d2c2, d2c3 = st.columns([2, 1, 2])
                with d2c1:
                    st.text_input("Denumire ", key="dist2_name")
                with d2c2:
                    st.number_input("% vanzari ", min_value=0, max_value=100,
                                    step=5, key="dist2_pct")
                with d2c3:
                    st.selectbox("Termen ", list(_TERMS_LABEL.keys()),
                                 format_func=lambda x: _TERMS_LABEL[x], key="dist2_terms")

            total_pct = st.session_state.get("dist1_pct", 100)
            if st.session_state.get("dist2_enabled", False):
                total_pct += st.session_state.get("dist2_pct", 0)
            if abs(total_pct - 100) > 1:
                st.warning(f"Suma distribuitori = {total_pct}% (trebuie 100%)")

        # ── Furnizori ─────────────────────────────────────────────────────────
        with st.expander("🏪 Furnizori", expanded=False):
            st.selectbox("Furnizor MP",       ["Auto-Optim", "Fragan A", "Fragan B"], key="mp_choice")
            st.selectbox("Furnizor Ambalaje", ["Auto-Optim", "Packa A",  "Packa B"],  key="pkg_choice")

        # ── Stoc & Calendar ───────────────────────────────────────────────────
        with st.expander("📦 Stoc & Calendar", expanded=False):
            st.slider("Zile stoc siguranta tinta", 30, 60, key="safety_days")
            st.number_input("Zile lucratoare/luna", min_value=20, max_value=23, key="work_days")

            st.caption("Materii prime (cant. fizice la inceputul lunii)")
            sb1, sb2 = st.columns(2)
            with sb1:
                st.number_input("Sapun olive (kg)",      min_value=0.0, step=1.0,   format="%.1f", key="bs_rm_soap_olive")
                st.number_input("Sapun lavender (kg)",   min_value=0.0, step=1.0,   format="%.1f", key="bs_rm_soap_lavender")
                st.number_input("Carcasa plastic (buc)", min_value=0.0, step=100.0, format="%.0f", key="bs_rm_plastic_case")
            with sb2:
                st.number_input("Carcasa carton (buc)",  min_value=0.0, step=100.0, format="%.0f", key="bs_rm_carton_case")
                st.number_input("Pungi plastic (buc)",   min_value=0.0, step=100.0, format="%.0f", key="bs_rm_plastic_bags")
                st.number_input("Cutii (buc)",           min_value=0.0, step=100.0, format="%.0f", key="bs_rm_boxes")

            st.caption("Produse finite (buc la inceputul lunii)")
            fg1, fg2 = st.columns(2)
            for idx, p in enumerate(PRODUCTS):
                col = fg1 if idx % 2 == 0 else fg2
                with col:
                    st.number_input(p, min_value=0.0, step=10.0, format="%.0f", key=f"bs_fg_{p}")

        # ── Optimizare Cash ───────────────────────────────────────────────────
        with st.expander("💰 Cash tinta sf. luna", expanded=False):
            st.number_input(
                "Cash maxim (EUR)",
                min_value=0.0, step=500.0, format="%.0f",
                key="cash_target_max",
                help="Surplusul se transfera automat in contul de economii.",
            )

        # ── Salvare / Incarcare ───────────────────────────────────────────────
        with st.expander("💾 Salvare / Incarcare", expanded=False):

            def _do_save():
                luna_val = st.session_state.get("luna", "")
                now      = datetime.now().strftime("%d.%m.%Y")
                name     = st.session_state.get("save_name_input", "").strip()
                name     = name or f"{luna_val}, {now}"
                data     = {k: st.session_state[k] for k in SAVE_KEYS if k in st.session_state}
                storage.save_state(name, data)
                st.session_state["save_name_input"] = ""
                st.session_state["_save_ok_msg"] = name

            default_name = f"{st.session_state.get('luna', '')}, {datetime.now():%d.%m.%Y}"
            st.text_input("Nume scenariu", placeholder=default_name, key="save_name_input")
            st.button("Salveaza", width='stretch', key="btn_save", on_click=_do_save)
            ok_msg = st.session_state.pop("_save_ok_msg", None)
            if ok_msg:
                st.success("Salvat: " + ok_msg)

            saves = storage.list_saves()
            if saves:
                opts = {
                    s["name"] + "  [" + s["luna"] + ", " + s["created_at"] + "]": s["id"]
                    for s in saves
                }
                sel = st.selectbox("Alege scenariul", list(opts.keys()), key="load_select")
                cl, cd = st.columns(2)
                if cl.button("Incarca", width='stretch', key="btn_load"):
                    loaded = storage.load_save(opts[sel])
                    for k, v in loaded.items():
                        st.session_state[k] = v
                    st.success("Date incarcate!")
                    st.rerun()
                if cd.button("Sterge", width='stretch', key="btn_del"):
                    storage.delete_save(opts[sel])
                    st.rerun()
            else:
                st.caption("Nicio salvare disponibila.")

    # ── Citire valori din session_state (dupa ce widget-urile au fost randate) ──
    ctrl    = st.session_state.get("ctrl", 50)
    qs      = st.session_state.get("q_sel_soap", _Q_OPTS[1])
    qc      = st.session_state.get("q_sel_cut",  _Q_OPTS[1])
    qp      = st.session_state.get("q_sel_pack", _Q_OPTS[1])
    q_soap  = int(qs[1]) - 1
    q_cut   = int(qc[1]) - 1
    q_pack  = int(qp[1]) - 1

    mp_choice    = st.session_state.get("mp_choice",    "Auto-Optim")
    pkg_choice   = st.session_state.get("pkg_choice",   "Auto-Optim")
    safety_days  = st.session_state.get("safety_days",  45)
    work_days    = st.session_state.get("work_days",     21)
    promo_budget = st.session_state.get("promo_budget",  0.0)

    distributors = [{
        "name":  st.session_state.get("dist1_name",  "Distribuitor 1"),
        "pct":   st.session_state.get("dist1_pct",   100) / 100.0,
        "terms": st.session_state.get("dist1_terms", 0),
    }]
    if st.session_state.get("dist2_enabled", False):
        distributors.append({
            "name":  st.session_state.get("dist2_name",  "Distribuitor 2"),
            "pct":   st.session_state.get("dist2_pct",   0) / 100.0,
            "terms": st.session_state.get("dist2_terms", 0),
        })

    return SidebarInputs(
        luna=st.session_state.get("luna", MONTHS[2]),
        ctrl=ctrl,
        q_soap=q_soap,
        q_cut=q_cut,
        q_pack=q_pack,
        prod_qty=prod_qty,
        sell_price=sell_price,
        mp_choice=mp_choice,
        pkg_choice=pkg_choice,
        safety_days=safety_days,
        work_days=work_days,
        promo_budget=promo_budget,
        distributors=distributors,
    )
