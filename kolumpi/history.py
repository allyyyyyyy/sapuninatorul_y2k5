# -*- coding: utf-8 -*-
"""
history.py – Functii ajutatoare pentru datele istorice lunare.
Nu contine cod Streamlit. Lucreaza cu dictionare simple.
"""

from kolumpi.constants import PRODUCTS


def revenue_from_record(record: dict) -> float:
    """Calculeaza revenue-ul din vanzarile unui record istoric."""
    sales  = record.get("sales_qty",  {})
    prices = record.get("sell_price", {})
    return sum(sales.get(p, 0) * prices.get(p, 0.0) for p in PRODUCTS)


def compute_pending_receivables(history: list) -> float:
    """
    Calculeaza suma ce se incaseaza in luna curenta din vanzarile anterioare,
    pe baza termenilor de plata ai distribuitorului din fiecare luna trecuta.

    history: lista de recorduri istorice ordonate cronologic (cel mai recent last).
    Returneaza suma in EUR datorata din luni anterioare.
    """
    pending = 0.0
    for months_back in [1, 2, 3]:
        if len(history) >= months_back:
            past = history[-months_back]
            rev  = revenue_from_record(past)
            for d in past.get("distributors", []):
                if d.get("terms", 0) == months_back:
                    pending += rev * d.get("pct", 0.0)
    return pending


def compute_current_cash_inflow(current_revenue: float, distributors: list) -> float:
    """
    Calculeaza incasarile din luna curenta (doar portiunea cash, fara delay).
    distributors: lista de dicts {name, pct (0-1.0), terms (0=cash, 1/2/3 luni)}.
    """
    cash_pct = sum(d.get("pct", 0.0) for d in distributors if d.get("terms", 0) == 0)
    return current_revenue * cash_pct


def pending_breakdown(history: list) -> list:
    """
    Returneaza detalii despre fiecare suma in asteptare (pentru afisare).
    [{luna, an, revenue, pct_card, terms, suma}]
    """
    rows = []
    for months_back in [1, 2, 3]:
        if len(history) >= months_back:
            past = history[-months_back]
            rev  = revenue_from_record(past)
            for d in past.get("distributors", []):
                if d.get("terms", 0) == months_back:
                    suma = rev * d.get("pct", 0.0)
                    rows.append({
                        "Luna":          f"{past.get('luna','')} An{past.get('an',1)}",
                        "Distribuitor":  d.get("name", "—"),
                        "Revenue luna":  rev,
                        "% card":        d.get("pct", 0.0) * 100,
                        "Termen (luni)": months_back,
                        "Suma":          suma,
                    })
    return rows
