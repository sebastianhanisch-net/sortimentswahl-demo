"""Gefrorene Messtabellen (JSON, erzeugt von tools/srt_make_tables.py, geprüft mit `--check`) und ihre Schlüssel.

Jede Zahl der Verdikte und der README, die aus einem Raster stammt, steht hier; die App rechnet diese Raster nicht neu."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = {
    "flaeche": ROOT / "srt_tab_flaeche.json",
    "mnl": ROOT / "srt_tab_mnl.json",
    "fehler": ROOT / "srt_tab_fehler.json",
    "regeln": ROOT / "srt_tab_regeln.json",
}


@lru_cache(maxsize=None)
def load(name: str) -> dict:
    with open(FILES[name], encoding="utf-8") as f:
        return json.load(f)


def flaeche_key(family: str, beta_key: str) -> str:
    return f"{family}|{beta_key}"


def flaeche_row(family: str, beta_key: str) -> dict | None:
    return load("flaeche")["zeilen"].get(flaeche_key(family, beta_key))


def haupt_cell(n: int, beta_key: str, sfac: float) -> dict | None:
    return load("mnl")["haupt"].get(f"{n}|{beta_key}|{sfac}")


def q0_cell(beta_key: str, q0: float) -> dict | None:
    return load("mnl")["q0"].get(f"{beta_key}|{q0}")


def marge_cell(index: int) -> dict | None:
    return load("mnl")["marge"].get(str(index))


def regeln_cell(beta_key: str, sfac: float) -> dict | None:
    return load("regeln")["zellen"].get(f"{beta_key}|{sfac}")


def fehler_row(art: str, param: float) -> dict | None:
    return load("fehler")["b14"].get(f"{art}|{param}")


def gemischt_row(h: float) -> dict | None:
    return load("fehler")["b15"].get(f"{h}")


def fmt(x: float, digits: int = 1) -> str:
    """Zahl mit deutschem Dezimalkomma (nur die Zahl, nie ein ganzer Satz)."""
    return f"{x:.{digits}f}".replace(".", ",")
