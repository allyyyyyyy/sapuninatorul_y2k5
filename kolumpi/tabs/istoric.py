# -*- coding: utf-8 -*-
"""
tabs/istoric.py – Tab "📅 Istoric"
Introducere date lunare reale si vizualizare trenduri.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from kolumpi import storage
from kolumpi.constants import PRODUCTS, MONTHS
from kolumpi.history   import revenue_from_record


_TERMS_LABEL = {0: "Cash (instant)", 1: "Card 1 luna", 2: "Card 2 luni", 3: "Card 3 luni"}


def _history_form(prefill: dict = None) -> dict | None:
    """Formular de introducere date luna istorica. Returneaza datele sau None."""
    p = prefill or {}

    col_luna, col_an = st.columns([3, 1])
    with col_luna:
        luna_idx = MONTHS.index(p.get("luna", MONTHS[0])) if p.get("luna") in MONTHS else 0
        luna = st.selectbox("Luna", MONTHS, index=luna_idx, key="_hist_luna")
    with col_an:
        an = st.number_input("An", min_value=1, max_value=10, value=int(p.get("an", 1)), key="_hist_an")

    st.markdown("**Vanzari (cantitati vandute efectiv catre distribuitori)**")
    sales_qty = {}
    sell_price = {}
    scols = st.columns(3)
    for i, prod in enumerate(PRODUCTS):
        with scols[i % 3]:
            sales_qty[prod]  = st.number_input(
                f"{prod} – buc vandute", min_value=0, step=100,
                value=int(p.get("sales_qty", {}).get(prod, 0)),
                key=f"_hist_sq_{prod}",
            )
            sell_price[prod] = st.number_input(
                f"{prod} – EUR/buc", min_value=0.0, step=0.10, format="%.2f",
                value=float(p.get("sell_price", {}).get(prod, 0.0)),
                key=f"_hist_sp_{prod}",
            )

    st.markdown("**Situatie financiara la finalul lunii**")
    fc1, fc2, fc3 = st.columns(3)
    with fc1:
        cash_end    = st.number_input("Cash final (EUR)", min_value=0.0, step=100.0, format="%.2f",
                                      value=float(p.get("cash_end", 0.0)), key="_hist_cash")
    with fc2:
        savings_end = st.number_input("Economii finale (EUR)", min_value=0.0, step=100.0, format="%.2f",
                                      value=float(p.get("savings_end", 0.0)), key="_hist_sav")
    with fc3:
        promo_budget = st.number_input("Budget promotie (EUR)", min_value=0.0, step=100.0, format="%.0f",
                                       value=float(p.get("promotion_budget", 0.0)), key="_hist_promo")

    st.markdown("**Distribuitori si termeni de plata**")
    dc1, dc2, dc3 = st.columns(3)
    with dc1:
        d1_name  = st.text_input("Dist. 1 – Denumire",
                                  value=p.get("distributors", [{}])[0].get("name", "Distribuitor 1"),
                                  key="_hist_d1n")
    with dc2:
        d1_pct   = st.slider("Dist. 1 – % vanzari", 0, 100,
                              value=int(p.get("distributors", [{}])[0].get("pct", 1.0) * 100),
                              key="_hist_d1p")
    with dc3:
        d1_terms = st.selectbox("Dist. 1 – Termen plata", [0, 1, 2, 3],
                                 format_func=lambda x: _TERMS_LABEL[x],
                                 index=int(p.get("distributors", [{}])[0].get("terms", 0)),
                                 key="_hist_d1t")

    has_dist2 = len(p.get("distributors", [])) > 1
    use_dist2 = st.checkbox("Distribuitor 2 activ", value=has_dist2, key="_hist_d2en")
    dist2_data = p.get("distributors", [{}, {}])
    d2 = dist2_data[1] if len(dist2_data) > 1 else {}

    if use_dist2:
        dc21, dc22, dc23 = st.columns(3)
        with dc21:
            d2_name  = st.text_input("Dist. 2 – Denumire", value=d2.get("name", "Distribuitor 2"),
                                      key="_hist_d2n")
        with dc22:
            d2_pct   = st.slider("Dist. 2 – % vanzari", 0, 100,
                                  value=int(d2.get("pct", 0.0) * 100), key="_hist_d2p")
        with dc23:
            d2_terms = st.selectbox("Dist. 2 – Termen plata", [0, 1, 2, 3],
                                     format_func=lambda x: _TERMS_LABEL[x],
                                     index=int(d2.get("terms", 0)), key="_hist_d2t")
    else:
        d2_name, d2_pct, d2_terms = "", 0, 0

    # Avertisment procente
    total_pct = d1_pct + (d2_pct if use_dist2 else 0)
    if abs(total_pct - 100) > 1:
        st.warning(f"Suma procentelor distribuitori = {total_pct}% (trebuie 100%)")

    if st.button("Salveaza luna", type="primary", key="_hist_save_btn"):
        distributors = [{"name": d1_name, "pct": d1_pct / 100.0, "terms": d1_terms}]
        if use_dist2:
            distributors.append({"name": d2_name, "pct": d2_pct / 100.0, "terms": d2_terms})

        return {
            "luna":             luna,
            "an":               int(an),
            "sales_qty":        sales_qty,
            "sell_price":       sell_price,
            "cash_end":         cash_end,
            "savings_end":      savings_end,
            "promotion_budget": promo_budget,
            "distributors":     distributors,
        }
    return None


def render() -> None:
    st.header("📅 Date Istorice Lunare")
    st.caption("Introduce datele reale din lunile anterioare pentru a activa predictiile.")

    records_meta = storage.list_history()
    n = len(records_meta)

    if n == 0:
        st.info("Niciun record istoric. Adauga prima luna mai jos.")
    else:
        # Sumar rapid – pills cu lunile introduse
        pills = "  ".join(
            f"`{r['luna']} An{r['an']}`" for r in records_meta
        )
        st.markdown(f"**{n} luni introduse:** {pills}")

    st.divider()

    # ── Adauga luna noua ──────────────────────────────────────────────────────
    with st.expander("Adauga / actualizeaza o luna", expanded=(n == 0)):
        result = _history_form()
        if result is not None:
            # Verifica daca exista deja o intrare pentru aceasta luna/an
            existing = [(r["id"], r["luna"], r["an"]) for r in records_meta]
            match = next((rid for rid, rl, ra in existing
                          if rl == result["luna"] and ra == result["an"]), None)
            if match:
                storage.update_history(match, result)
                st.success(f"Actualizat: {result['luna']} An{result['an']}")
            else:
                storage.save_history(result)
                st.success(f"Salvat: {result['luna']} An{result['an']}")
            st.rerun()

    # ── Tabel si delete ───────────────────────────────────────────────────────
    if n > 0:
        st.divider()
        st.subheader("Recorduri salvate")

        all_records = storage.get_all_history()
        tbl_rows = []
        for rec in all_records:
            rev = revenue_from_record(rec)
            dist_str = " | ".join(
                f"{d.get('name','?')} {d.get('pct',0)*100:.0f}% {_TERMS_LABEL.get(d.get('terms',0),'?')}"
                for d in rec.get("distributors", [])
            )
            tbl_rows.append({
                "Luna":         f"{rec['luna']} An{rec['an']}",
                "Revenue":      f"€{rev:,.0f}",
                "Cash final":   f"€{rec.get('cash_end', 0):,.0f}",
                "Promotie":     f"€{rec.get('promotion_budget', 0):,.0f}",
                "Distribuitori": dist_str,
            })
        st.dataframe(pd.DataFrame(tbl_rows), width='stretch', hide_index=True)

        # Delete
        del_opts = {f"{r['luna']} An{r['an']} (salvat {r['created_at']})": r["id"]
                    for r in records_meta}
        del_sel = st.selectbox("Sterge record", list(del_opts.keys()), key="_hist_del_sel")
        if st.button("Sterge", key="_hist_del_btn"):
            storage.delete_history_record(del_opts[del_sel])
            st.rerun()

    # ── Grafice trenduri ─────────────────────────────────────────────────────
    if n >= 2:
        st.divider()
        st.subheader("Trenduri vanzari")

        all_records = storage.get_all_history()
        x_labels = [f"{r['luna']} An{r['an']}" for r in all_records]

        fig = go.Figure()
        for p in PRODUCTS:
            vals = [r.get("sales_qty", {}).get(p, 0) for r in all_records]
            fig.add_trace(go.Scatter(x=x_labels, y=vals, name=p, mode="lines+markers"))
        fig.update_layout(
            title="Vanzari per produs (buc)", height=350,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            yaxis={"gridcolor": "rgba(128,128,128,0.2)"},
            legend={"orientation": "h", "y": -0.2},
        )
        st.plotly_chart(fig, width='stretch')

        # Revenue si cash trend
        revenues  = [revenue_from_record(r) for r in all_records]
        cash_vals = [r.get("cash_end", 0) for r in all_records]
        fig2 = go.Figure()
        fig2.add_trace(go.Bar(x=x_labels, y=revenues, name="Revenue", marker_color="#27ae60"))
        fig2.add_trace(go.Scatter(x=x_labels, y=cash_vals, name="Cash final",
                                   mode="lines+markers", line=dict(color="#f39c12", width=2),
                                   yaxis="y2"))
        fig2.update_layout(
            title="Revenue & Cash final", height=300,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            yaxis={"title": "Revenue (EUR)", "gridcolor": "rgba(128,128,128,0.2)"},
            yaxis2={"title": "Cash (EUR)", "overlaying": "y", "side": "right"},
            legend={"orientation": "h", "y": -0.25},
        )
        st.plotly_chart(fig2, width='stretch')
