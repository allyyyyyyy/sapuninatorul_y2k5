# -*- coding: utf-8 -*-
"""
state.py - Initializare session state Streamlit.
Apeleaza init_session_state() o singura data la inceputul aplicatiei.
"""

import streamlit as st
from kolumpi.constants import HR_BASE, MONTHS, PRODUCTS, DEF_PROD, DEF_PRICE


# Solduri initiale balanta (luna precedenta, An 1)
BS_DEF = {
    # Imobilizari - valori nete
    "bs_intangible":      5000.00,
    "bs_land":            1000000.00,
    "bs_constructions":   1881250.00,
    "bs_machines":        729166.84,
    # Stocuri - VALORI TOTALE NETE (citite direct din balanta tiparita)
    "bs_rm_total":        217900.30,
    "bs_fg_total":        122475.89,
    # Cantitati individuale MP - in sidebar (pentru MRP precis)
    "bs_rm_soap_olive":   0.0,
    "bs_rm_soap_lavender": 0.0,
    "bs_rm_plastic_case": 0.0,
    "bs_rm_carton_case":  0.0,
    "bs_rm_plastic_bags": 0.0,
    "bs_rm_boxes":        0.0,
    # Cantitati individuale PF - in sidebar (pentru planificare productie)
    "bs_fg_OliPlas":      0.0,
    "bs_fg_LavPlas":      0.0,
    "bs_fg_DuoPlas":      0.0,
    "bs_fg_OliBox":       0.0,
    "bs_fg_LavBox":       0.0,
    "bs_fg_DuoBox":       0.0,
    # Active curente - creante & disponibilitati
    "bs_receivables":     359179.68,
    "bs_ded_vat":         132316.06,
    "bs_tax_advance":     25000.00,
    "bs_securities":      0.00,
    "bs_savings":         300000.00,
    "bs_cash":            766972.74,
    # Capitaluri proprii
    "bs_capital":         2500000.00,
    "bs_legal_res":       38404.89,
    "bs_optional_res":    729692.98,
    "bs_retained":        0.00,
    "bs_profit_loss":     210238.16,
    # Datorii pe termen lung
    "bs_loan_balance":    1139114.29,
    # Optimizare cash - tinta maxima sf. luna
    "cash_target_max":    5000.0,
    # Datorii curente
    "bs_suppliers":       541080.81,
    "bs_vat_coll":        144598.37,
    "bs_income_tax":      222699.30,
    "bs_overdraft":       0.00,
}

# ── Cheile de salvat in SQLite (toate datele operationale) ───────────────────
SAVE_KEYS: list = (
    list(BS_DEF.keys())
    + ["luna", "dark_mode", "ctrl",
       "q_sel_soap", "q_sel_cut", "q_sel_pack",
       "mp_choice", "pkg_choice", "safety_days", "work_days",
       "promo_budget",
       "dist1_name", "dist1_pct", "dist1_terms",
       "dist2_enabled", "dist2_name", "dist2_pct", "dist2_terms"]
    + [f"hr_cnt_{k}" for k in HR_BASE]
    + [f"hr_sal_{k}" for k in HR_BASE]
    + [f"hr_bon_{k}" for k in HR_BASE]
    + [f"qty_{p}"   for p in PRODUCTS]
    + [f"sp_{p}"    for p in PRODUCTS]
)


def init_session_state() -> None:
    """Initializeaza toate cheile session_state cu valorile implicite."""

    # Dark mode
    st.session_state.setdefault("dark_mode", False)

    # HR
    for k, v in HR_BASE.items():
        st.session_state.setdefault(f"hr_cnt_{k}", v["count"])
        st.session_state.setdefault(f"hr_sal_{k}", v["salary"])
        st.session_state.setdefault(f"hr_bon_{k}", 0)

    # Balanta
    for k, v in BS_DEF.items():
        st.session_state.setdefault(k, v)

    # Sidebar – widget-uri cu key= (necesare pentru persistenta save/load)
    st.session_state.setdefault("luna",            MONTHS[2])   # Martie
    st.session_state.setdefault("ctrl",            50)
    q_default = "Q2 - Standard"
    st.session_state.setdefault("q_sel_soap", q_default)
    st.session_state.setdefault("q_sel_cut",  q_default)
    st.session_state.setdefault("q_sel_pack", q_default)
    # Solver – calitate separata
    st.session_state.setdefault("sol_q_soap",     q_default)
    st.session_state.setdefault("sol_q_cut",      q_default)
    st.session_state.setdefault("sol_q_pack",     q_default)
    st.session_state.setdefault("sol_target_rev", 0.0)
    st.session_state.setdefault("sol_mp_sup",     "Auto-Optim")
    st.session_state.setdefault("sol_pkg_sup",    "Auto-Optim")
    st.session_state.setdefault("_solver_results", [])
    st.session_state.setdefault("_solver_ran",     False)
    st.session_state.setdefault("_save_ok_msg",   None)
    st.session_state.setdefault("mp_choice",       "Auto-Optim")
    st.session_state.setdefault("pkg_choice",      "Auto-Optim")
    st.session_state.setdefault("safety_days",     45)
    st.session_state.setdefault("work_days",       21)
    st.session_state.setdefault("save_name_input", "")

    # Distributie & promotie
    st.session_state.setdefault("promo_budget",    0.0)
    st.session_state.setdefault("dist1_name",      "Distribuitor 1")
    st.session_state.setdefault("dist1_pct",       100)
    st.session_state.setdefault("dist1_terms",     0)
    st.session_state.setdefault("dist2_enabled",   False)
    st.session_state.setdefault("dist2_name",      "Distribuitor 2")
    st.session_state.setdefault("dist2_pct",       0)
    st.session_state.setdefault("dist2_terms",     0)

    # Cantitati productie & preturi (deja au key= in sidebar)
    for p in PRODUCTS:
        st.session_state.setdefault(f"qty_{p}", DEF_PROD[p])
        st.session_state.setdefault(f"sp_{p}",  DEF_PRICE[p])
