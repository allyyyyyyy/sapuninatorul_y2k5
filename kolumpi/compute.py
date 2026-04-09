# -*- coding: utf-8 -*-
"""
compute.py – Motorul de calcul al aplicatiei Kolumpi.
run_compute(inputs) primeste SidebarInputs si returneaza ComputeCtx.
Nu contine niciun apel streamlit.
"""

import math
from dataclasses import dataclass, field
from typing import Dict

import streamlit as st

from kolumpi.constants import (
    BOM_SOAP, BOM_CUT_H, BOM_PACK_H,
    PRODUCTS, MAT_KEYS,
    SUP_MP, SUP_PKG, SUP_MP_DELIV,
    TRANSPORT, WORKSHOP,
    ITAX, PTAX, OD_M, SAV_ANN,
    LOAN_PARAMS, HR_BASE,
)
from kolumpi.sidebar import SidebarInputs
from kolumpi.history import compute_pending_receivables, compute_current_cash_inflow


# ── Dataclass rezultat ────────────────────────────────────────────────────────

@dataclass
class ComputeCtx:
    """Toate variabilele calculate din inputs + session_state."""

    inputs: SidebarInputs

    # BOM efectiv (ajustat calitate + control)
    ctrl_time: float = 0.0
    ctrl_mat:  float = 0.0
    eff_soap:  float = 0.0
    eff_cut_h: float = 0.0
    eff_pack_h: float = 0.0

    # Capacitate & utilizare utilaje
    max_cut_h:    float = 0.0
    max_pack_h:   float = 0.0
    total_cut_h:  float = 0.0
    total_pack_h: float = 0.0
    cut_util:     float = 0.0
    pack_util:    float = 0.0

    # Materiale
    mat_gross:   Dict = field(default_factory=dict)
    existing_rm: Dict = field(default_factory=dict)
    fg_existing: Dict = field(default_factory=dict)
    safety_qty:  Dict = field(default_factory=dict)
    mat_order:   Dict = field(default_factory=dict)

    # Furnizori alesi
    mp_sup:  str = ""
    pkg_sup: str = ""

    # Costuri aprovizionare
    mp_cost:          float = 0.0
    pkg_cost:         float = 0.0
    transport_total:  float = 0.0

    # Costuri atelier
    cw:          Dict  = field(default_factory=dict)
    pw:          Dict  = field(default_factory=dict)
    depr_total:  float = 0.0
    opex_ex_dep: float = 0.0

    # Revenue & marja
    revenue:       float = 0.0
    gross_margin:  float = 0.0
    gm_pct:        float = 0.0

    # HR agregate
    hr_brut:   float = 0.0
    hr_bonus:  float = 0.0
    hr_cost:   float = 0.0
    total_emp: int   = 0

    # Credit
    loan_bal: float = 0.0
    loan_int: float = 0.0
    loan_cap: float = 0.0
    loan_end: float = 0.0

    # Trezorerie
    bs_cash:      float = 0.0
    bs_savings:   float = 0.0
    sav_income:   float = 0.0
    int_exp:      float = 0.0
    od_int:       float = 0.0
    est_cash_end: float = 0.0

    # Trezorerie reala (cash flow pe baza distribuitori + receivables)
    pending_receivables: float = 0.0   # incasari din luni anterioare
    cash_in_current:     float = 0.0   # incasari cash din luna curenta
    cash_in_total:       float = 0.0   # total intrari cash
    mp_cash_payment:     float = 0.0   # plata efectiva MP (ajustata livrare furnizor)
    promo_cost:          float = 0.0   # buget promovare

    # Optimizare cash – transfer excedent → economii
    cash_target_max:      float = 5000.0  # tinta maxima cash sf. luna
    cash_transfer_to_sav: float = 0.0     # suma de transferat automat
    est_cash_end_opt:     float = 0.0     # cash dupa transfer (= min(est_cash_end, target))
    bs_savings_end:       float = 0.0     # economii dupa transfer

    # P&L
    ebitda:     float = 0.0
    ebit:       float = 0.0
    ebt:        float = 0.0
    income_tax: float = 0.0
    net_profit: float = 0.0
    net_pct:    float = 0.0

    # Break-even
    fixed_tot: float = 0.0
    var_tot:   float = 0.0
    var_ratio: float = 0.0
    cm_ratio:  float = 0.0
    breakeven: float = 0.0

    # Calitate (indici 0/1/2 corespunzand Q1/Q2/Q3)
    q_soap:  int   = 1
    q_cut:   int   = 1
    q_pack:  int   = 1
    q_score: float = 0.0

    # Balanta
    rm_val_bs:    float = 0.0
    fg_val_bs:    float = 0.0
    total_active: float = 0.0
    total_equity: float = 0.0
    total_lt:     float = 0.0
    total_cur_l:  float = 0.0
    total_pasive: float = 0.0
    balance_diff: float = 0.0


# ── Functii ajutatoare ────────────────────────────────────────────────────────

def _best_mp(q: int) -> str:
    """Returneaza furnizorul MP cu cel mai mic cost total pentru calitatea q."""
    cA = SUP_MP["Fragan A"]["soap_olive"][q] + SUP_MP["Fragan A"]["soap_lavender"][q]
    cB = SUP_MP["Fragan B"]["soap_olive"][q] + SUP_MP["Fragan B"]["soap_lavender"][q]
    return "Fragan A" if cA <= cB else "Fragan B"


def _best_pkg(q: int) -> str:
    """Returneaza furnizorul ambalaje cu cel mai mic cost total pentru calitatea q."""
    cA = sum(SUP_PKG["Packa A"][m][q] for m in ["plastic_case", "carton_case", "plastic_bags", "boxes"])
    cB = sum(SUP_PKG["Packa B"][m][q] for m in ["plastic_case", "carton_case", "plastic_bags", "boxes"])
    return "Packa A" if cA <= cB else "Packa B"


def _transport_cost(mat: str, qty: float) -> float:
    """Calculeaza costul de transport in loturi intregi."""
    if qty <= 0:
        return 0.0
    return math.ceil(qty / TRANSPORT[mat]["lot"]) * TRANSPORT[mat]["cost"]


def _workshop_cost(key: str, hours: float) -> Dict:
    """Calculeaza costurile unui atelier (fix, mentenanta, depreciere, variabil)."""
    w = WORKSHOP[key]
    fix = w["fixed_m"]
    mnt = w["maint_pm"] * w["machines"]
    dep = w["depr_pm"] * w["machines"]
    var = hours * 60 * w["var_min"]
    return {"fix": fix, "mnt": mnt, "dep": dep, "var": var, "tot": fix + mnt + dep + var}


# ── Motorul principal ─────────────────────────────────────────────────────────

def run_compute(inputs: SidebarInputs, history: list = None) -> ComputeCtx:
    """Calculeaza toti indicatorii din inputs si session_state. Returneaza ComputeCtx."""
    if history is None:
        from kolumpi import storage
        history = storage.get_all_history()

    ctx = ComputeCtx(inputs=inputs)
    q_soap = inputs.q_soap   # calitate sapun (material)
    q_cut  = inputs.q_cut    # calitate cutting (timp prelucrare)
    q_pack = inputs.q_pack   # calitate packaging (timp prelucrare)

    ctx.q_soap = q_soap
    ctx.q_cut  = q_cut
    ctx.q_pack = q_pack

    # ── BOM efectiv (calitate independenta per element) ────────────────────────
    ctx.ctrl_time  = 1.0 + (inputs.ctrl / 100) * 0.50
    ctx.ctrl_mat   = 1.0 - (inputs.ctrl / 100) * 0.20
    ctx.eff_soap   = BOM_SOAP[q_soap]   * ctx.ctrl_mat
    ctx.eff_cut_h  = BOM_CUT_H[q_cut]  * ctx.ctrl_time
    ctx.eff_pack_h = BOM_PACK_H[q_pack] * ctx.ctrl_time

    # ── Capacitate & utilizare ────────────────────────────────────────────────
    ctx.max_cut_h    = WORKSHOP["cutting"]["machines"]   * WORKSHOP["cutting"]["hours_year"]   / 12
    ctx.max_pack_h   = WORKSHOP["packaging"]["machines"] * WORKSHOP["packaging"]["hours_year"] / 12
    ctx.total_cut_h  = sum(inputs.prod_qty[p] * ctx.eff_cut_h  for p in PRODUCTS)
    ctx.total_pack_h = sum(inputs.prod_qty[p] * ctx.eff_pack_h for p in PRODUCTS)
    ctx.cut_util     = ctx.total_cut_h  / ctx.max_cut_h  * 100 if ctx.max_cut_h  > 0 else 0.0
    ctx.pack_util    = ctx.total_pack_h / ctx.max_pack_h * 100 if ctx.max_pack_h > 0 else 0.0

    # ── Necesar brut materiale ────────────────────────────────────────────────
    ctx.mat_gross = {m: 0.0 for m in MAT_KEYS}
    for p, bom in PRODUCTS.items():
        qty = inputs.prod_qty[p]
        for m in ["soap_olive", "soap_lavender"]:
            if bom[m]:
                ctx.mat_gross[m] += qty * ctx.eff_soap
        for m in ["plastic_case", "carton_case", "plastic_bags", "boxes"]:
            if bom[m]:
                ctx.mat_gross[m] += float(qty)

    # ── Stocuri existente MP (cantitati din sidebar) ──────────────────────────
    ctx.existing_rm = {
        "soap_olive":    st.session_state["bs_rm_soap_olive"],
        "soap_lavender": st.session_state["bs_rm_soap_lavender"],
        "plastic_case":  st.session_state["bs_rm_plastic_case"],
        "carton_case":   st.session_state["bs_rm_carton_case"],
        "plastic_bags":  st.session_state["bs_rm_plastic_bags"],
        "boxes":         st.session_state["bs_rm_boxes"],
    }

    # ── Stocuri existente PF (cantitati din sidebar) ──────────────────────────
    ctx.fg_existing = {p: st.session_state[f"bs_fg_{p}"] for p in PRODUCTS}

    # ── Stoc de siguranta tinta ───────────────────────────────────────────────
    wd = inputs.work_days
    ctx.safety_qty = {
        m: (ctx.mat_gross[m] / wd) * inputs.safety_days if wd > 0 else 0.0
        for m in MAT_KEYS
    }

    # ── Comanda neta MRP ──────────────────────────────────────────────────────
    ctx.mat_order = {
        m: max(0.0, ctx.mat_gross[m] + ctx.safety_qty[m] - ctx.existing_rm[m])
        for m in MAT_KEYS
    }

    # ── Furnizori alesi ───────────────────────────────────────────────────────
    ctx.mp_sup  = _best_mp(q_soap)  if inputs.mp_choice  == "Auto-Optim" else inputs.mp_choice
    ctx.pkg_sup = _best_pkg(q_pack) if inputs.pkg_choice == "Auto-Optim" else inputs.pkg_choice

    # ── Costuri aprovizionare ─────────────────────────────────────────────────
    ctx.mp_cost = (
        ctx.mat_order["soap_olive"]    * SUP_MP[ctx.mp_sup]["soap_olive"][q_soap] +
        ctx.mat_order["soap_lavender"] * SUP_MP[ctx.mp_sup]["soap_lavender"][q_soap]
    )
    ctx.pkg_cost = sum(
        ctx.mat_order[m] * SUP_PKG[ctx.pkg_sup][m][q_pack]
        for m in ["plastic_case", "carton_case", "plastic_bags", "boxes"]
    )
    ctx.transport_total = sum(_transport_cost(m, ctx.mat_order[m]) for m in MAT_KEYS)

    # ── Costuri atelier ───────────────────────────────────────────────────────
    ctx.cw = _workshop_cost("cutting",   ctx.total_cut_h)
    ctx.pw = _workshop_cost("packaging", ctx.total_pack_h)
    ctx.depr_total  = ctx.cw["dep"] + ctx.pw["dep"]
    ctx.opex_ex_dep = (ctx.cw["fix"] + ctx.cw["mnt"] + ctx.cw["var"] +
                       ctx.pw["fix"] + ctx.pw["mnt"] + ctx.pw["var"])

    # ── Revenue & marja bruta ─────────────────────────────────────────────────
    ctx.revenue      = sum(inputs.prod_qty[p] * inputs.sell_price[p] for p in PRODUCTS)
    ctx.gross_margin = ctx.revenue - ctx.mp_cost - ctx.pkg_cost - ctx.transport_total
    ctx.gm_pct       = ctx.gross_margin / ctx.revenue * 100 if ctx.revenue > 0 else 0.0

    # ── HR ────────────────────────────────────────────────────────────────────
    ctx.hr_brut   = sum(st.session_state[f"hr_cnt_{k}"] * st.session_state[f"hr_sal_{k}"] for k in HR_BASE)
    ctx.hr_bonus  = sum(st.session_state[f"hr_cnt_{k}"] * st.session_state[f"hr_bon_{k}"] for k in HR_BASE)
    ctx.hr_cost   = ctx.hr_brut * (1 + PTAX) + ctx.hr_bonus
    ctx.total_emp = sum(st.session_state[f"hr_cnt_{k}"] for k in HR_BASE)

    # ── Promovare ────────────────────────────────────────────────────────────
    ctx.promo_cost = inputs.promo_budget

    # ── EBITDA / EBIT ─────────────────────────────────────────────────────────
    ctx.ebitda = ctx.gross_margin - ctx.opex_ex_dep - ctx.hr_cost - ctx.promo_cost
    ctx.ebit   = ctx.ebitda - ctx.depr_total

    # ── Credit ────────────────────────────────────────────────────────────────
    ctx.loan_bal = st.session_state["bs_loan_balance"]
    ctx.loan_int = ctx.loan_bal * LOAN_PARAMS["rate_m"]
    ctx.loan_cap = LOAN_PARAMS["payment"] - ctx.loan_int - LOAN_PARAMS["insurance"]
    ctx.loan_end = ctx.loan_bal - ctx.loan_cap

    # ── Trezorerie ────────────────────────────────────────────────────────────
    ctx.bs_cash    = st.session_state["bs_cash"]
    ctx.bs_savings = st.session_state["bs_savings"]
    ctx.sav_income = ctx.bs_savings * SAV_ANN / 12
    ctx.int_exp    = ctx.loan_int + LOAN_PARAMS["insurance"]
    ctx.od_int     = max(0.0, -ctx.bs_cash) * OD_M

    # ── P&L final ─────────────────────────────────────────────────────────────
    ctx.ebt        = ctx.ebit - ctx.int_exp - ctx.od_int + ctx.sav_income
    ctx.income_tax = max(0.0, ctx.ebt * ITAX)
    ctx.net_profit = ctx.ebt - ctx.income_tax
    ctx.net_pct    = ctx.net_profit / ctx.revenue * 100 if ctx.revenue > 0 else 0.0

    # ── Trezorerie reala (cash flow pe baza distribuitori) ───────────────────
    # Incasari: receivables din luni anterioare + portiunea cash a lunii curente
    ctx.pending_receivables = compute_pending_receivables(history)
    ctx.cash_in_current     = compute_current_cash_inflow(ctx.revenue, inputs.distributors)
    ctx.cash_in_total       = ctx.pending_receivables + ctx.cash_in_current

    # Plata MP: Fragan A = 100% acum, Fragan B = 60% acum (40% luna viitoare)
    ctx.mp_cash_payment = ctx.mp_cost * SUP_MP_DELIV.get(ctx.mp_sup, 1.0)

    # Cash final estimat (baza cash reala)
    ctx.est_cash_end = (
        ctx.bs_cash
        + ctx.cash_in_total
        + ctx.sav_income
        - ctx.mp_cash_payment
        - ctx.pkg_cost
        - ctx.transport_total
        - ctx.hr_cost          # brut + contributii angajator (platite lunar)
        - ctx.promo_cost
        - LOAN_PARAMS["payment"]
        - ctx.income_tax
    )

    # ── Optimizare cash – excedent → economii ────────────────────────────────
    # Daca cash_end depaseste tinta (implicit €5,000), surplusul se transfera in
    # contul de economii; daca cash_end este negativ, nu se face niciun transfer.
    ctx.cash_target_max      = st.session_state["cash_target_max"]
    ctx.cash_transfer_to_sav = max(0.0, ctx.est_cash_end - ctx.cash_target_max)
    ctx.est_cash_end_opt     = ctx.est_cash_end - ctx.cash_transfer_to_sav
    ctx.bs_savings_end       = ctx.bs_savings + ctx.cash_transfer_to_sav

    # ── Break-even ────────────────────────────────────────────────────────────
    ctx.fixed_tot = (ctx.cw["fix"] + ctx.cw["mnt"] + ctx.cw["dep"] +
                     ctx.pw["fix"] + ctx.pw["mnt"] + ctx.pw["dep"] +
                     ctx.hr_cost + ctx.int_exp + ctx.promo_cost)
    ctx.var_tot   = ctx.mp_cost + ctx.pkg_cost + ctx.transport_total + ctx.cw["var"] + ctx.pw["var"]
    ctx.var_ratio = ctx.var_tot / ctx.revenue if ctx.revenue > 0 else 0.0
    ctx.cm_ratio  = 1 - ctx.var_ratio
    ctx.breakeven = ctx.fixed_tot / ctx.cm_ratio if ctx.cm_ratio > 0 else 0.0

    # ── Scor calitate ─────────────────────────────────────────────────────────
    q_avg = (q_soap + q_cut + q_pack) / 3
    ctx.q_score = ((q_avg + 1) / 3) * 100 * 0.6 + inputs.ctrl * 0.4

    # ── Totaluri balanta ──────────────────────────────────────────────────────
    ctx.rm_val_bs    = st.session_state["bs_rm_total"]
    ctx.fg_val_bs    = st.session_state["bs_fg_total"]
    ctx.total_active = (
        st.session_state["bs_intangible"] + st.session_state["bs_land"] +
        st.session_state["bs_constructions"] + st.session_state["bs_machines"] +
        ctx.rm_val_bs + ctx.fg_val_bs +
        st.session_state["bs_receivables"] + st.session_state["bs_ded_vat"] +
        st.session_state["bs_tax_advance"] + st.session_state["bs_securities"] +
        ctx.bs_savings + ctx.bs_cash
    )
    ctx.total_equity = (
        st.session_state["bs_capital"] + st.session_state["bs_legal_res"] +
        st.session_state["bs_optional_res"] + st.session_state["bs_retained"] +
        st.session_state["bs_profit_loss"]
    )
    ctx.total_lt    = ctx.loan_bal
    ctx.total_cur_l = (
        st.session_state["bs_suppliers"] + st.session_state["bs_vat_coll"] +
        st.session_state["bs_income_tax"] + st.session_state["bs_overdraft"]
    )
    ctx.total_pasive = ctx.total_equity + ctx.total_lt + ctx.total_cur_l
    ctx.balance_diff = ctx.total_active - ctx.total_pasive

    return ctx
