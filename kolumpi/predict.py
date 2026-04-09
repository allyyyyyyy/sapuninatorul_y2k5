# -*- coding: utf-8 -*-
"""
predict.py – Motor de predictii pentru luna urmatoare.
Foloseste medii ponderate si trend liniar pe datele istorice.
Nu contine cod Streamlit.
"""

import numpy as np

from kolumpi.constants import PRODUCTS
from kolumpi.history   import revenue_from_record, compute_pending_receivables


# ── Utilitare ─────────────────────────────────────────────────────────────────

def _weighted_avg(values: list) -> float:
    """Medie ponderata cu greutate mai mare pe valorile recente."""
    if not values:
        return 0.0
    n = len(values)
    weights = [1 + i for i in range(n)]   # 1, 2, 3, ... n (oldest=1, newest=n)
    return sum(w * v for w, v in zip(weights, values)) / sum(weights)


def _trend_slope(values: list) -> float:
    """Panta trendului liniar (unitati/luna). 0.0 daca < 2 puncte."""
    if len(values) < 2:
        return 0.0
    x = np.arange(len(values), dtype=float)
    coeffs = np.polyfit(x, values, 1)
    return float(coeffs[0])


# ── Predictii per produs ──────────────────────────────────────────────────────

def predict_product_sales(history: list, product: str) -> dict:
    """
    Prezice vanzarile pentru un produs in luna urmatoare.
    Returneaza: {pred, trend_pct, confidence, last, history_values}
    """
    sales = [h.get("sales_qty", {}).get(product, 0) for h in history]

    if not sales:
        return {"pred": 0, "trend_pct": 0.0, "confidence": "none", "last": 0, "history_values": []}

    last   = sales[-1]
    w_avg  = _weighted_avg(sales)
    slope  = _trend_slope(sales)

    # Predictie = medie ponderata + 50% din trend (amortizat sa nu extrapoleze prea mult)
    pred = max(0, round(w_avg + slope * 0.5))

    trend_pct = (slope / last * 100) if last > 0 else 0.0
    confidence = "buna" if len(sales) >= 3 else ("limitata" if len(sales) >= 1 else "nula")

    return {
        "pred":           pred,
        "trend_pct":      trend_pct,
        "confidence":     confidence,
        "last":           last,
        "history_values": sales,
    }


def suggest_production(sales_pred: int, current_fg_stock: float,
                        safety_days: int, work_days: int) -> int:
    """
    Cantitatea de productie sugerata pentru a acoperi cererea + stocul de siguranta.
    prod = vanzari_pred + stoc_tinta_end - stoc_curent
    stoc_tinta = vanzari_pred / work_days * safety_days
    """
    if work_days <= 0:
        return sales_pred
    daily_sales     = sales_pred / work_days
    target_end_stock = daily_sales * safety_days
    return max(0, round(sales_pred + target_end_stock - current_fg_stock))


def suggest_price(history: list, product: str) -> float:
    """
    Sugereaza pretul pe baza celui mai recent pret practicat.
    Daca exista mai multe luni, ia pretul mediu ponderat (cu greutate pe luni recente).
    """
    prices = [h.get("sell_price", {}).get(product, 0.0) for h in history]
    prices = [p for p in prices if p > 0]
    if not prices:
        return 0.0
    return round(_weighted_avg(prices), 2)


# ── Predictii cash ────────────────────────────────────────────────────────────

def suggest_promotion(history: list) -> float:
    """Buget promotie sugerat: media ponderata a lunilor anterioare."""
    budgets = [h.get("promotion_budget", 0.0) for h in history if h.get("promotion_budget", 0.0) > 0]
    if not budgets:
        return 0.0
    return round(_weighted_avg(budgets), -2)   # rotunjit la suta


# ── Generare predictii complete ───────────────────────────────────────────────

def generate_predictions(history: list, fg_stocks: dict,
                          safety_days: int = 45, work_days: int = 21) -> dict:
    """
    Genereaza predictii complete pentru luna urmatoare.

    Parametri:
        history      – lista recorduri istorice ordonate cronologic
        fg_stocks    – stocuri curente PF {product: qty}
        safety_days  – zile stoc de siguranta tinta
        work_days    – zile lucratoare luna urmatoare

    Returneaza: dict cu predictii per produs + sugestii generale
    """
    products_pred = {}
    for p in PRODUCTS:
        sp = predict_product_sales(history, p)
        prod_sugg  = suggest_production(sp["pred"], fg_stocks.get(p, 0), safety_days, work_days)
        price_sugg = suggest_price(history, p)
        products_pred[p] = {
            **sp,
            "prod_suggested":  prod_sugg,
            "price_suggested": price_sugg,
        }

    # Incasari pendinte din luni anterioare (calcul exact din termeni plata)
    pending_rec = compute_pending_receivables(history)

    # Sugestie promotie
    promo_sugg = suggest_promotion(history)

    # Mesaje de sugestie
    suggestions = []
    for p, data in products_pred.items():
        tpct = data["trend_pct"]
        if data["confidence"] == "nula":
            continue
        if abs(tpct) >= 5:
            dir_str = "creste" if tpct > 0 else "scade"
            suggestions.append(
                f"**{p}**: cerere in {dir_str} ({tpct:+.1f}%/luna) "
                f"→ productie sugerata **{data['prod_suggested']:,} buc**"
            )

    if pending_rec > 0:
        suggestions.append(f"Incasari asteptate din luni anterioare: **€{pending_rec:,.0f}**")

    if promo_sugg > 0:
        suggestions.append(f"Budget promotie sugerat (medie istorica): **€{promo_sugg:,.0f}**")

    n = len(history)
    data_quality = "buna" if n >= 3 else ("limitata" if n >= 1 else "insuficienta")

    return {
        "products":            products_pred,
        "pending_receivables": pending_rec,
        "promo_suggested":     promo_sugg,
        "suggestions":         suggestions,
        "data_quality":        data_quality,
        "months_available":    n,
    }
