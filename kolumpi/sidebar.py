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
    luna:        str
    ctrl:        int
    q_soap:      int
    q_cut:       int
    q_pack:      int
    prod_qty:    Dict[str, int]
    sell_price:  Dict[str, float]
    mp_choice:   str
    pkg_choice:  str
    safety_days: int
    work_days:   int


def render_sidebar() -> SidebarInputs:
    """Randeaza sidebar-ul si returneaza valorile selectate."""
    with st.sidebar:
        hc1, hc2 = st.columns([3, 1])
        with hc1:
            st.markdown("## Kolumpi")
            st.caption("Decision Engine - An 1")
        with hc2:
            lbl = "Moon" if not st.session_state.dark_mode else "Sun"
            if st.button(lbl, key="dm_btn"):
                st.session_state.dark_mode = not st.session_state.dark_mode
                st.rerun()
        st.divider()

        # Nota: widgets cu key= NU primesc value= explicit –
        # valoarea initiala vine din setdefault() in init_session_state().
        # Aceasta evita eroarea Streamlit >=1.24 de conflict value/session_state.

        luna = st.selectbox("Luna curenta", MONTHS, key="luna")

        st.subheader("Control si Calitate")
        ctrl = st.slider(
            "Nivel Control (0-100)", 0, 100, key="ctrl",
            help="+50% timp masini la ctrl=100 | -20% consum sapun la ctrl=100",
        )
        q_opts = ["Q1 - Economic", "Q2 - Standard", "Q3 - Premium"]
        st.caption("Alege calitatea independent pe fiecare element BOM:")
        cq1, cq2, cq3 = st.columns(3)
        with cq1:
            qs = st.selectbox("Sapun",    q_opts, key="q_sel_soap")
        with cq2:
            qc = st.selectbox("Cutting",  q_opts, key="q_sel_cut")
        with cq3:
            qp = st.selectbox("Packaging",q_opts, key="q_sel_pack")
        q_soap = int(qs[1]) - 1
        q_cut  = int(qc[1]) - 1
        q_pack = int(qp[1]) - 1

        st.subheader("Cantitati Productie (buc/luna)")
        prod_qty: Dict[str, int] = {}
        for p in PRODUCTS:
            prod_qty[p] = st.number_input(p, min_value=0, step=100, key=f"qty_{p}")

        st.subheader("Preturi Vanzare (EUR/buc)")
        sell_price: Dict[str, float] = {}
        for p in PRODUCTS:
            sell_price[p] = st.number_input(
                f"EUR {p}", min_value=0.0, step=0.10, format="%.2f", key=f"sp_{p}"
            )

        st.subheader("Furnizori")
        mp_choice  = st.selectbox("Furnizor MP",       ["Auto-Optim", "Fragan A", "Fragan B"], key="mp_choice")
        pkg_choice = st.selectbox("Furnizor Ambalaje", ["Auto-Optim", "Packa A",  "Packa B"],  key="pkg_choice")

        st.subheader("Stoc si Calendar")
        safety_days = st.slider("Zile stoc siguranta tinta", 30, 60, key="safety_days")
        work_days   = st.number_input("Zile lucratoare/luna", min_value=20, max_value=23, key="work_days")

        st.divider()
        st.subheader("Stocuri Initiale (la inceputul lunii)")
        st.caption("Cantitatile fizice existente - folosite in MRP si planificarea productiei.")

        with st.expander("Materii Prime (cantitati)", expanded=False):
            sb1, sb2 = st.columns(2)
            with sb1:
                st.number_input("Sapun olive (kg)",      min_value=0.0, step=1.0,   format="%.1f", key="bs_rm_soap_olive")
                st.number_input("Sapun lavender (kg)",   min_value=0.0, step=1.0,   format="%.1f", key="bs_rm_soap_lavender")
                st.number_input("Carcasa plastic (buc)", min_value=0.0, step=100.0, format="%.0f", key="bs_rm_plastic_case")
            with sb2:
                st.number_input("Carcasa carton (buc)",  min_value=0.0, step=100.0, format="%.0f", key="bs_rm_carton_case")
                st.number_input("Pungi plastic (buc)",   min_value=0.0, step=100.0, format="%.0f", key="bs_rm_plastic_bags")
                st.number_input("Cutii (buc)",           min_value=0.0, step=100.0, format="%.0f", key="bs_rm_boxes")

        with st.expander("Produse Finite (buc)", expanded=False):
            fg1, fg2 = st.columns(2)
            for idx, p in enumerate(PRODUCTS):
                col = fg1 if idx % 2 == 0 else fg2
                with col:
                    st.number_input(f"{p} (buc)", min_value=0.0, step=10.0, format="%.0f", key=f"bs_fg_{p}")

        st.divider()
        st.subheader("Optimizare Cash")
        st.number_input(
            "Cash maxim sf. luna (EUR)",
            min_value=0.0, step=500.0, format="%.0f",
            key="cash_target_max",
            help="Surplusul peste aceasta valoare se transfera automat in contul de economii.",
        )

        # ── Salvare / Incarcare date (SQLite) ────────────────────────────────────
        st.divider()
        st.subheader("Salvare / Incarcare Date")

        def _do_save():
            luna  = st.session_state.get("luna", "")
            now   = datetime.now().strftime("%d.%m.%Y")
            name  = st.session_state.get("save_name_input", "").strip()
            name  = name or f"{luna}, {now}"
            data  = {k: st.session_state[k] for k in SAVE_KEYS if k in st.session_state}
            storage.save_state(name, data)
            st.session_state["save_name_input"] = ""   # sigur in callback
            st.session_state["_save_ok_msg"] = name

        with st.expander("Salveaza scenariul curent", expanded=False):
            default_name = f"{st.session_state.get('luna', '')}, {datetime.now():%d.%m.%Y}"
            st.text_input("Nume scenariu", placeholder=default_name, key="save_name_input")
            st.button("Salveaza", use_container_width=True, key="btn_save", on_click=_do_save)
            ok_msg = st.session_state.pop("_save_ok_msg", None)
            if ok_msg:
                st.success("Salvat: " + ok_msg)

        saves = storage.list_saves()
        with st.expander("Incarca salvare (" + str(len(saves)) + " disponibile)", expanded=False):
            if saves:
                opts = {
                    s["name"] + "  [" + s["luna"] + ", " + s["created_at"] + "]": s["id"]
                    for s in saves
                }
                sel = st.selectbox("Alege scenariul", list(opts.keys()), key="load_select")
                cl, cd = st.columns(2)
                if cl.button("Incarca", use_container_width=True, key="btn_load"):
                    loaded = storage.load_save(opts[sel])
                    for k, v in loaded.items():
                        st.session_state[k] = v
                    st.success("Date incarcate!")
                    st.rerun()
                if cd.button("Sterge", use_container_width=True, key="btn_del"):
                    storage.delete_save(opts[sel])
                    st.rerun()
            else:
                st.caption("Nicio salvare disponibila.")

    return SidebarInputs(
        luna=luna,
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
    )
