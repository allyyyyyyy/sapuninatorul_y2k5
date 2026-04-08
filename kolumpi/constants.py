# -*- coding: utf-8 -*-
"""
constants.py – Toate constantele statice ale aplicatiei Kolumpi.
Nu importa streamlit. Nu are efecte secundare.
"""

# ── BOM (Bill of Materials) per unitate, pe 3 niveluri de calitate ────────────
BOM_SOAP   = [0.10, 0.15, 0.20]   # kg sapun/unitate  [Q1, Q2, Q3]
BOM_CUT_H  = [0.05, 0.08, 0.10]   # ore cutting/unitate
BOM_PACK_H = [0.10, 0.16, 0.22]   # ore packaging/unitate

# ── Produse & retete de materiale ─────────────────────────────────────────────
PRODUCTS = {
    "OliPlas": {"soap_olive": 1, "soap_lavender": 0, "plastic_case": 1, "carton_case": 0, "plastic_bags": 0, "boxes": 0},
    "LavPlas": {"soap_olive": 0, "soap_lavender": 1, "plastic_case": 1, "carton_case": 0, "plastic_bags": 0, "boxes": 0},
    "DuoPlas": {"soap_olive": 1, "soap_lavender": 1, "plastic_case": 0, "carton_case": 0, "plastic_bags": 1, "boxes": 0},
    "OliBox":  {"soap_olive": 1, "soap_lavender": 0, "plastic_case": 0, "carton_case": 1, "plastic_bags": 0, "boxes": 0},
    "LavBox":  {"soap_olive": 0, "soap_lavender": 1, "plastic_case": 0, "carton_case": 1, "plastic_bags": 0, "boxes": 0},
    "DuoBox":  {"soap_olive": 1, "soap_lavender": 1, "plastic_case": 0, "carton_case": 0, "plastic_bags": 0, "boxes": 1},
}

MAT_KEYS  = ["soap_olive", "soap_lavender", "plastic_case", "carton_case", "plastic_bags", "boxes"]
MAT_LABEL = {
    "soap_olive":    "Sapun olive (kg)",
    "soap_lavender": "Sapun lavender (kg)",
    "plastic_case":  "Carcasa plastic (buc)",
    "carton_case":   "Carcasa carton (buc)",
    "plastic_bags":  "Pungi plastic (buc)",
    "boxes":         "Cutii (buc)",
}
MAT_UNIT = {m: ("kg" if "soap" in m else "buc") for m in MAT_KEYS}

# ── Furnizori ─────────────────────────────────────────────────────────────────
SUP_MP = {
    "Fragan A": {"soap_olive": [3.00, 4.00, 5.00], "soap_lavender": [3.50, 4.50, 5.50]},
    "Fragan B": {"soap_olive": [2.60, 3.60, 4.40], "soap_lavender": [2.70, 3.90, 4.50]},
}
SUP_PKG = {
    "Packa A": {
        "plastic_case": [0.06, 0.08, 0.10], "carton_case":  [0.10, 0.12, 0.15],
        "plastic_bags": [0.13, 0.15, 0.18], "boxes":        [0.21, 0.24, 0.28],
    },
    "Packa B": {
        "plastic_case": [0.04, 0.06, 0.08], "carton_case":  [0.06, 0.08, 0.11],
        "plastic_bags": [0.08, 0.10, 0.13], "boxes":        [0.15, 0.18, 0.21],
    },
}
# Fractie livrata luna curenta (restul luna viitoare)
SUP_MP_DELIV = {"Fragan A": 1.0, "Fragan B": 0.60}

# ── Transport ─────────────────────────────────────────────────────────────────
TRANSPORT = {
    "soap_olive":    {"lot": 100,   "cost": 20.0},
    "soap_lavender": {"lot": 100,   "cost": 20.0},
    "plastic_case":  {"lot": 10000, "cost": 50.0},
    "carton_case":   {"lot": 10000, "cost": 70.0},
    "plastic_bags":  {"lot": 5000,  "cost": 30.0},
    "boxes":         {"lot": 5000,  "cost": 40.0},
}

# ── Atelier de productie ───────────────────────────────────────────────────────
WORKSHOP = {
    "cutting":   {"machines": 3, "hours_year": 9100, "fixed_m": 1500, "maint_pm": 2000, "var_min": 0.90, "depr_pm": 2500.00},
    "packaging": {"machines": 4, "hours_year": 9100, "fixed_m": 1500, "maint_pm": 2000, "var_min": 1.10, "depr_pm": 3333.33},
}

# ── Rate fiscale & financiare ─────────────────────────────────────────────────
VAT_R    = 0.20   # TVA
ITAX     = 0.25   # impozit pe profit
PTAX     = 0.50   # contributii angajator (50% din brut)
OD_M     = 0.01   # dobanda lunara descoperit de cont
SAV_ANN  = 0.02   # dobanda anuala cont economii
STOCK_CM = 0.01   # comision tranzactie actiuni

# ── Parametri credit ─────────────────────────────────────────────────────────
LOAN_PARAMS = {
    "rate_m":    0.003,     # rata dobanda lunara (3.6% anual)
    "payment":   16890.35,  # rata lunara totala (€)
    "insurance": 354.17,    # asigurare lunara (€)
    "months_left": 76,      # luni ramase
}

# ── HR – structura de baza ───────────────────────────────────────────────────
HR_BASE = {
    "Productie – Directori":     {"dept": "Productie",     "count": 1,  "salary": 5000},
    "Productie – Executivi":     {"dept": "Productie",     "count": 3,  "salary": 3500},
    "Productie – Angajati":      {"dept": "Productie",     "count": 10, "salary": 2250},
    "Aprovizionare – Directori": {"dept": "Aprovizionare", "count": 1,  "salary": 4500},
    "Aprovizionare – Executivi": {"dept": "Aprovizionare", "count": 2,  "salary": 2500},
    "Aprovizionare – Angajati":  {"dept": "Aprovizionare", "count": 5,  "salary": 2250},
    "Adm&Fin – Directori":       {"dept": "Adm&Fin",       "count": 1,  "salary": 6000},
    "Adm&Fin – Executivi":       {"dept": "Adm&Fin",       "count": 4,  "salary": 3500},
    "Adm&Fin – Angajati":        {"dept": "Adm&Fin",       "count": 8,  "salary": 2500},
    "Inovare – Angajati":        {"dept": "Inovare",       "count": 2,  "salary": 3250},
}

# ── Diverse ───────────────────────────────────────────────────────────────────
MONTHS = [
    "Ianuarie", "Februarie", "Martie", "Aprilie", "Mai", "Iunie",
    "Iulie", "August", "Septembrie", "Octombrie", "Noiembrie", "Decembrie",
]

DEF_PROD  = {"OliPlas": 4000, "LavPlas": 3500, "DuoPlas": 2000, "OliBox": 1500, "LavBox": 1500, "DuoBox": 1000}
DEF_PRICE = {"OliPlas": 8.50, "LavPlas": 8.50, "DuoPlas": 10.00, "OliBox": 9.00, "LavBox": 9.00, "DuoBox": 11.00}
