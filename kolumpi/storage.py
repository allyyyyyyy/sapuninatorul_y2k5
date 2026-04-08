# -*- coding: utf-8 -*-
"""
storage.py - Persistenta date cu SQLite.

Functii: save_state / list_saves / load_save / delete_save
BD: kolumpi_data.db (langa kolumpi_app.py, pe Desktop)
"""

import os
import json
import sqlite3
from datetime import datetime

# Calea catre baza de date (langa kolumpi_app.py)
DB_PATH = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kolumpi_data.db")
)


def _conn() -> sqlite3.Connection:
    """Deschide conexiunea si creeaza tabela daca nu exista."""
    con = sqlite3.connect(DB_PATH)
    con.execute("""
        CREATE TABLE IF NOT EXISTS saves (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT    NOT NULL,
            luna       TEXT    DEFAULT '',
            created_at TEXT    NOT NULL,
            data       TEXT    NOT NULL
        )
    """)
    con.commit()
    return con


def save_state(name: str, data: dict) -> int:
    """Salveaza un scenariu. Returneaza id-ul inregistrarii noi."""
    con  = _conn()
    now  = datetime.now().strftime("%d.%m.%Y %H:%M")
    luna = str(data.get("luna", ""))
    cur  = con.execute(
        "INSERT INTO saves (name, luna, created_at, data) VALUES (?, ?, ?, ?)",
        (name, luna, now, json.dumps(data, ensure_ascii=False)),
    )
    con.commit()
    rid = cur.lastrowid
    con.close()
    return rid


def list_saves() -> list:
    """Returneaza lista salvarilor: [{id, name, luna, created_at}] desc."""
    con  = _conn()
    rows = con.execute(
        "SELECT id, name, luna, created_at FROM saves ORDER BY created_at DESC"
    ).fetchall()
    con.close()
    return [{"id": r[0], "name": r[1], "luna": r[2], "created_at": r[3]} for r in rows]


def load_save(save_id: int) -> dict:
    """Incarca datele pentru save_id. Returneaza {} daca nu gaseste."""
    con = _conn()
    row = con.execute("SELECT data FROM saves WHERE id = ?", (save_id,)).fetchone()
    con.close()
    return json.loads(row[0]) if row else {}


def delete_save(save_id: int) -> None:
    """Sterge inregistrarea cu save_id."""
    con = _conn()
    con.execute("DELETE FROM saves WHERE id = ?", (save_id,))
    con.commit()
    con.close()
